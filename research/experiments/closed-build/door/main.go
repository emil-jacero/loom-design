// PROTOTYPE. A door for code that only reads from the outside: a forward proxy with a list of
// hosts for each caller. The caller is known by a token that it sends as the proxy's user name.
// An encrypted call stays encrypted end to end: the door sees the host and the size, not the content.
// Throwaway code for the experiment in this folder. Standard library only.
package main

import (
	"context"
	"encoding/base64"
	"encoding/json"
	"flag"
	"io"
	"log"
	"maps"
	"net"
	"net/http"
	"os"
	"strings"
	"sync"
	"time"
)

type caller struct {
	Name  string   `json:"name"`
	For   string   `json:"for"`
	Hosts []string `json:"hosts"` // "pypi.org" is one host, ".pythonhosted.org" is every host under it
}

type entry struct {
	Time    string `json:"time"`
	Caller  string `json:"caller"`
	For     string `json:"for,omitempty"`
	Kind    string `json:"kind"` // "tunnel" for an encrypted call, "plain" for an open one
	Host    string `json:"host"`
	Path    string `json:"path,omitempty"` // only seen in an open call
	Refused string `json:"refused,omitempty"`
	Status  int    `json:"status,omitempty"`
	Up      int64  `json:"bytes_up"`
	Down    int64  `json:"bytes_down"`
	Ms      int64  `json:"ms"`
}

var (
	callers map[string]caller
	journal *os.File
	mu      sync.Mutex
)

func record(e entry) {
	e.Time = time.Now().UTC().Format(time.RFC3339)
	line, _ := json.Marshal(e)
	mu.Lock()
	journal.Write(append(line, '\n'))
	mu.Unlock()
}

// who finds the caller by the token in the Proxy-Authorization header.
func who(r *http.Request) (caller, bool) {
	h := r.Header.Get("Proxy-Authorization")
	if !strings.HasPrefix(h, "Basic ") {
		return caller{}, false
	}
	raw, err := base64.StdEncoding.DecodeString(h[6:])
	if err != nil {
		return caller{}, false
	}
	token, _, _ := strings.Cut(string(raw), ":")
	c, ok := callers[token]
	return c, ok
}

func allowed(c caller, host string) bool {
	for _, h := range c.Hosts {
		if host == h || (strings.HasPrefix(h, ".") && strings.HasSuffix(host, h)) {
			return true
		}
	}
	return false
}

func handle(w http.ResponseWriter, r *http.Request) {
	start := time.Now()
	host := r.URL.Hostname()
	kind := "plain"
	if r.Method == http.MethodConnect {
		kind = "tunnel"
		host, _, _ = net.SplitHostPort(r.Host)
	}
	e := entry{Kind: kind, Host: host}
	c, ok := who(r)
	if !ok {
		e.Caller, e.Refused = "unknown", "no known token"
		record(e)
		w.Header().Set("Proxy-Authenticate", `Basic realm="door"`)
		http.Error(w, "door: no known token", http.StatusProxyAuthRequired)
		return
	}
	e.Caller, e.For = c.Name, c.For
	if host == "" || !allowed(c, host) {
		e.Refused = "host not granted"
		record(e)
		http.Error(w, "door: host not granted", http.StatusForbidden)
		return
	}
	if kind == "tunnel" {
		up, err := net.DialTimeout("tcp", r.Host, 15*time.Second)
		if err != nil {
			e.Refused = "outside did not answer"
			record(e)
			http.Error(w, "door: "+err.Error(), http.StatusBadGateway)
			return
		}
		conn, _, err := w.(http.Hijacker).Hijack()
		if err != nil {
			up.Close()
			return
		}
		conn.Write([]byte("HTTP/1.1 200 Connection established\r\n\r\n"))
		done := make(chan int64, 1)
		go func() { n, _ := io.Copy(up, conn); up.(*net.TCPConn).CloseWrite(); done <- n }()
		e.Down, _ = io.Copy(conn, up)
		conn.Close()
		e.Up = <-done
		up.Close()
		e.Status, e.Ms = 200, time.Since(start).Milliseconds()
		record(e)
		return
	}
	// An open call: the door makes it and passes the reply on.
	// Some clients close their side for writing once the request is sent, which ends the context of r.
	out := r.Clone(context.WithoutCancel(r.Context()))
	out.RequestURI = ""
	out.Header.Del("Proxy-Authorization")
	out.Header.Del("Proxy-Connection")
	res, err := (&http.Transport{Proxy: nil}).RoundTrip(out)
	e.Path = r.URL.Path
	if err != nil {
		e.Refused = "outside did not answer: " + err.Error()
		record(e)
		http.Error(w, "door: "+err.Error(), http.StatusBadGateway)
		return
	}
	defer res.Body.Close()
	maps.Copy(w.Header(), res.Header)
	w.WriteHeader(res.StatusCode)
	e.Down, _ = io.Copy(w, res.Body)
	e.Status, e.Ms = res.StatusCode, time.Since(start).Milliseconds()
	record(e)
}

func main() {
	listen := flag.String("listen", "127.0.0.1:18092", "address to listen on")
	config := flag.String("config", "callers.json", "the callers and their hosts")
	out := flag.String("journal", "journal.jsonl", "where each call is written")
	flag.Parse()
	raw, err := os.ReadFile(*config)
	if err != nil {
		log.Fatal(err)
	}
	if err := json.Unmarshal(raw, &callers); err != nil {
		log.Fatal(err)
	}
	journal, err = os.OpenFile(*out, os.O_CREATE|os.O_WRONLY|os.O_APPEND, 0o644)
	if err != nil {
		log.Fatal(err)
	}
	log.Fatal((&http.Server{Addr: *listen, Handler: http.HandlerFunc(handle)}).ListenAndServe())
}
