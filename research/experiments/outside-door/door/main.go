// PROTOTYPE, throwaway. The outside door: a stand-in for the kernel of Loom.
// A tool in a sandbox points its ordinary client at this program in place of the
// outside system. The door knows the launch by the token in the address, asks a
// connector (a WebAssembly module) which act the call is, checks the grant of the
// launch, puts in the real credential, passes the call on and records it.
package main

import (
	"bytes"
	"context"
	"encoding/base64"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"os"
	"slices"
	"strings"
	"sync"
	"sync/atomic"
	"time"

	"github.com/tetratelabs/wazero"
	"github.com/tetratelabs/wazero/api"
	"github.com/tetratelabs/wazero/imports/wasi_snapshot_preview1"
)

type grant struct {
	Connection string   `json:"connection"`
	Acts       []string `json:"acts"`
	Repos      []string `json:"repos"`
}

type launch struct {
	Name   string  `json:"name"`
	Run    string  `json:"run"`
	Start  string  `json:"start"` // who started the run: the end of the chain
	Grants []grant `json:"grants"`
}

type connection struct {
	Upstream  string `json:"upstream"`
	Connector string `json:"connector"`
	User      string `json:"user"`
	SecretEnv string `json:"secret_env"`
	compiled  wazero.CompiledModule
}

type config struct {
	Launches    map[string]*launch     `json:"launches"`
	Connections map[string]*connection `json:"connections"`
}

type verdict struct {
	Act    string   `json:"act"`
	Repo   string   `json:"repo"`
	Refs   []string `json:"refs,omitempty"`
	Reason string   `json:"reason,omitempty"`
}

var (
	cfg     config
	rt      wazero.Runtime
	seq     atomic.Int64
	journal *os.File
	jmu     sync.Mutex
)

func record(e map[string]any) {
	e["at"] = time.Now().UTC().Format(time.RFC3339Nano)
	b, _ := json.Marshal(e)
	jmu.Lock()
	journal.Write(append(b, '\n'))
	jmu.Unlock()
}

// judge starts a fresh instance of the connector for each call, so that one
// call can leave nothing behind for the next.
func judge(ctx context.Context, c *connection, in []byte) (verdict, time.Duration, error) {
	t := time.Now()
	var v verdict
	ctx, cancel := context.WithTimeout(ctx, 500*time.Millisecond)
	defer cancel()
	mc := wazero.NewModuleConfig().WithName(fmt.Sprint("c", seq.Add(1))).WithStartFunctions("_initialize").WithSysNanotime().WithSysWalltime()
	m, err := rt.InstantiateModule(ctx, c.compiled, mc)
	if err != nil {
		return v, time.Since(t), err
	}
	defer m.Close(ctx)
	p, err := m.ExportedFunction("alloc").Call(ctx, uint64(len(in)))
	if err != nil {
		return v, time.Since(t), err
	}
	if !m.Memory().Write(uint32(p[0]), in) {
		return v, time.Since(t), fmt.Errorf("could not write to the module")
	}
	r, err := m.ExportedFunction("judge").Call(ctx, p[0], uint64(len(in)))
	if err != nil {
		return v, time.Since(t), err
	}
	out, ok := m.Memory().Read(uint32(r[0]>>32), uint32(r[0]))
	if !ok {
		return v, time.Since(t), fmt.Errorf("could not read from the module")
	}
	err = json.Unmarshal(out, &v)
	return v, time.Since(t), err
}

func allowed(l *launch, conn string, v verdict) bool {
	for _, g := range l.Grants {
		if g.Connection == conn && slices.Contains(g.Acts, v.Act) && slices.Contains(g.Repos, v.Repo) {
			return true
		}
	}
	return false
}

func handle(w http.ResponseWriter, r *http.Request) {
	t0 := time.Now()
	// /launch/<token>/<connection>/<the path at the outside system>
	parts := strings.SplitN(strings.TrimPrefix(r.URL.Path, "/"), "/", 4)
	if len(parts) < 4 || parts[0] != "launch" {
		http.Error(w, "the door: no such address", http.StatusNotFound)
		return
	}
	l, ok := cfg.Launches[parts[1]]
	if !ok {
		record(map[string]any{"refused": "unknown launch", "path": "/launch/…/" + parts[2] + "/" + parts[3]})
		http.Error(w, "the door: unknown launch", http.StatusUnauthorized)
		return
	}
	c, ok := cfg.Connections[parts[2]]
	if !ok {
		http.Error(w, "the door: no such connection", http.StatusNotFound)
		return
	}
	path := "/" + parts[3]
	body, err := io.ReadAll(io.LimitReader(r.Body, 256<<20))
	if err != nil {
		http.Error(w, "the door: could not read the call", http.StatusBadRequest)
		return
	}
	head := body
	if len(head) > 64<<10 {
		head = head[:64<<10]
	}
	in, _ := json.Marshal(map[string]string{"method": r.Method, "path": path, "query": r.URL.RawQuery, "body": base64.StdEncoding.EncodeToString(head)})
	v, took, err := judge(r.Context(), c, in)
	_, _, placeholder := r.BasicAuth()
	e := map[string]any{
		"launch": l.Name, "run": l.Run, "for": l.Start, "connection": parts[2],
		"method": r.Method, "path": path, "act": v.Act, "repo": v.Repo, "refs": v.Refs,
		"judge_ms": float64(took.Microseconds()) / 1000, "came_with_a_placeholder": placeholder,
	}
	if err != nil {
		e["refused"] = "the connector failed: " + err.Error()
		record(e)
		http.Error(w, "the door: the connector failed", http.StatusBadGateway)
		return
	}
	if !allowed(l, parts[2], v) {
		e["refused"] = "no grant for this act"
		if v.Reason != "" {
			e["reason"] = v.Reason
		}
		record(e)
		http.Error(w, fmt.Sprintf("the door: launch %s has no grant for the act %q on %s", l.Name, v.Act, v.Repo), http.StatusForbidden)
		return
	}
	out, _ := http.NewRequestWithContext(r.Context(), r.Method, c.Upstream+path+"?"+r.URL.RawQuery, bytes.NewReader(body))
	for k, vs := range r.Header {
		if k == "Authorization" || k == "Connection" || k == "Expect" { // the placeholder stops here
			continue
		}
		out.Header[k] = vs
	}
	out.SetBasicAuth(c.User, os.Getenv(c.SecretEnv)) // the real credential, which the launch never saw
	res, err := http.DefaultClient.Do(out)
	if err != nil {
		e["refused"] = "the outside system did not answer"
		record(e)
		http.Error(w, "the door: the outside system did not answer", http.StatusBadGateway)
		return
	}
	defer res.Body.Close()
	for k, vs := range res.Header {
		w.Header()[k] = vs
	}
	w.WriteHeader(res.StatusCode)
	n, _ := io.Copy(w, res.Body)
	e["status"] = res.StatusCode
	e["bytes_out"] = len(body)
	e["bytes_back"] = n
	e["door_ms"] = float64(time.Since(t0).Microseconds()) / 1000
	record(e)
}

func main() {
	ctx := context.Background()
	b, err := os.ReadFile(os.Args[1])
	if err != nil {
		panic(err)
	}
	if err := json.Unmarshal(b, &cfg); err != nil {
		panic(err)
	}
	journal, err = os.OpenFile(os.Args[3], os.O_CREATE|os.O_WRONLY|os.O_APPEND, 0o644)
	if err != nil {
		panic(err)
	}
	rt = wazero.NewRuntimeWithConfig(ctx, wazero.NewRuntimeConfigCompiler().WithMemoryLimitPages(512).WithCloseOnContextDone(true))
	wasi_snapshot_preview1.MustInstantiate(ctx, rt)
	for name, c := range cfg.Connections {
		code, err := os.ReadFile(c.Connector)
		if err != nil {
			panic(err)
		}
		t := time.Now()
		c.compiled, err = rt.CompileModule(ctx, code)
		if err != nil {
			panic(err)
		}
		var imports []string
		for _, f := range c.compiled.ImportedFunctions() {
			m, n, _ := f.Import()
			imports = append(imports, m+"."+n)
		}
		fmt.Fprintf(os.Stderr, "connector of %s: %d KB, compiled in %s, imports: %s\n", name, len(code)/1024, time.Since(t).Round(time.Millisecond), strings.Join(imports, " "))
	}
	var _ api.Module
	fmt.Fprintln(os.Stderr, "door on", os.Args[2])
	if err := http.ListenAndServe(os.Args[2], http.HandlerFunc(handle)); err != nil {
		panic(err)
	}
}
