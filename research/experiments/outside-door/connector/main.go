// PROTOTYPE, throwaway. A connector for git over HTTP, as a WebAssembly module.
// It has one job: look at one call and say which act it is. It imports nothing
// from its host but what the Go runtime needs (clock, random numbers). It makes no call.
package main

import (
	"encoding/base64"
	"encoding/json"
	"strings"
	"unsafe"
)

var keep = map[uint32][]byte{}

//go:wasmexport alloc
func alloc(n uint32) uint32 {
	b := make([]byte, n+1)
	p := uint32(uintptr(unsafe.Pointer(unsafe.SliceData(b))))
	keep[p] = b
	return p
}

type call struct {
	Method string `json:"method"`
	Path   string `json:"path"`
	Query  string `json:"query"`
	Body   string `json:"body"` // the first bytes of the body, base64
}

type verdict struct {
	Act    string   `json:"act"`
	Repo   string   `json:"repo"`
	Refs   []string `json:"refs,omitempty"`
	Reason string   `json:"reason,omitempty"`
}

const zeros = "0000000000000000000000000000000000000000"

// commands reads the pkt-lines that open a receive-pack body: "old new ref".
func commands(b []byte) (out [][3]string, ok bool) {
	for len(b) >= 4 {
		var n int
		for _, c := range b[:4] {
			n <<= 4
			switch {
			case c >= '0' && c <= '9':
				n |= int(c - '0')
			case c >= 'a' && c <= 'f':
				n |= int(c-'a') + 10
			default:
				return out, false
			}
		}
		if n == 0 { // flush: the commands end here
			return out, true
		}
		if n < 4 || n > len(b) {
			return out, false
		}
		line := string(b[4:n])
		b = b[n:]
		if i := strings.IndexByte(line, 0); i >= 0 {
			line = line[:i]
		}
		f := strings.Fields(line)
		if len(f) != 3 || len(f[0]) < 40 || len(f[1]) < 40 {
			return out, false
		}
		out = append(out, [3]string{f[0], f[1], f[2]})
	}
	return out, false
}

func judge(c call) verdict {
	p := c.Path
	switch {
	case strings.HasSuffix(p, "/info/refs"):
		repo := strings.TrimSuffix(p, "/info/refs")
		switch {
		case strings.Contains(c.Query, "service=git-upload-pack"):
			return verdict{Act: "read", Repo: repo}
		case strings.Contains(c.Query, "service=git-receive-pack"):
			return verdict{Act: "push", Repo: repo, Reason: "the first call of a push"}
		}
		return verdict{Act: "unknown", Repo: repo, Reason: "info/refs with no known service"}
	case strings.HasSuffix(p, "/git-upload-pack") && c.Method == "POST":
		return verdict{Act: "read", Repo: strings.TrimSuffix(p, "/git-upload-pack")}
	case strings.HasSuffix(p, "/git-receive-pack") && c.Method == "POST":
		repo := strings.TrimSuffix(p, "/git-receive-pack")
		body, err := base64.StdEncoding.DecodeString(c.Body)
		if err != nil {
			return verdict{Act: "unknown", Repo: repo, Reason: "body is not base64"}
		}
		cmds, ok := commands(body)
		if !ok {
			return verdict{Act: "unknown", Repo: repo, Reason: "could not read the commands of the push"}
		}
		if len(cmds) == 0 { // git first sends an empty call to find out whether it must sign in
			return verdict{Act: "push", Repo: repo, Reason: "an empty first call"}
		}
		v := verdict{Act: "push", Repo: repo}
		for _, k := range cmds {
			v.Refs = append(v.Refs, k[2])
			switch {
			case strings.HasPrefix(k[1], zeros):
				v.Act = "delete-ref"
			case !strings.HasPrefix(k[2], "refs/heads/") && v.Act != "delete-ref":
				v.Act = "push-other-ref"
			}
		}
		return v
	}
	return verdict{Act: "unknown", Reason: "no git call that this connector knows"}
}

//go:wasmexport judge
func judgeExport(ptr, n uint32) uint64 {
	in := keep[ptr][:n]
	delete(keep, ptr)
	var c call
	var v verdict
	if err := json.Unmarshal(in, &c); err != nil {
		v = verdict{Act: "unknown", Reason: "bad input"}
	} else {
		v = judge(c)
	}
	out, _ := json.Marshal(v)
	p := alloc(uint32(len(out)))
	copy(keep[p], out)
	return uint64(p)<<32 | uint64(len(out))
}

func main() {}
