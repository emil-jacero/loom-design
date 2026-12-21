// PROTOTYPE, throwaway. A fake git forge: bare repos served by git's own HTTP
// backend, behind one credential. It counts the calls that came without it.
package main

import (
	"encoding/json"
	"fmt"
	"net/http"
	"net/http/cgi"
	"os"
	"sync"
)

func main() {
	root, addr, secret, backend := os.Args[1], os.Args[2], os.Getenv("FORGE_SECRET"), os.Args[3]
	var mu sync.Mutex
	stats := map[string]int{}
	h := &cgi.Handler{Path: backend, Env: []string{"GIT_PROJECT_ROOT=" + root, "GIT_HTTP_EXPORT_ALL=1", "REMOTE_USER=loom-agent"}}
	http.HandleFunc("/_stats", func(w http.ResponseWriter, r *http.Request) {
		mu.Lock()
		defer mu.Unlock()
		json.NewEncoder(w).Encode(stats)
	})
	http.HandleFunc("/", func(w http.ResponseWriter, r *http.Request) {
		user, pass, ok := r.BasicAuth()
		mu.Lock()
		if !ok || user != "loom-agent" || pass != secret {
			stats["refused"]++
			if ok {
				stats["refused with the placeholder"]++
			}
			mu.Unlock()
			w.Header().Set("WWW-Authenticate", `Basic realm="forge"`)
			http.Error(w, "the forge wants its credential", http.StatusUnauthorized)
			return
		}
		stats["served"]++
		stats["served "+r.Method+" "+r.URL.Path]++
		mu.Unlock()
		h.ServeHTTP(w, r)
	})
	fmt.Fprintln(os.Stderr, "forge on", addr)
	http.ListenAndServe(addr, nil)
}
