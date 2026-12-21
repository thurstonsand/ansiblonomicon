// Caddy admits YoRHa and the Access-verified tunnel. Only this process needs
// the rotating service key. Browsers receive Crypt's ordinary session cookie.
package main

import (
	"bytes"
	"encoding/json"
	"errors"
	"log"
	"net"
	"net/http"
	"net/http/httputil"
	"os"
	"time"
)

const host = "mail.thurstons.house"
const backend = "http://127.0.0.1:52732"

func forwarded(r *http.Request) {
	r.Host = host
	r.Header.Set("X-Forwarded-Host", host)
	r.Header.Set("X-Forwarded-Proto", "https")
}

type sessions struct{ http.RoundTripper }

func (s sessions) RoundTrip(r *http.Request) (*http.Response, error) {
	res, err := s.RoundTripper.RoundTrip(r)
	if err != nil || r.Method != "GET" || r.URL.Path != "/api/info" || res.StatusCode != 401 {
		return res, err
	}
	res.Body.Close()
	data, err := os.ReadFile("profile/service.json")
	if err != nil {
		return nil, err
	}
	var registration struct {
		Secret string `json:"secret"`
	}
	if err := json.Unmarshal(data, &registration); err != nil {
		return nil, err
	}
	body, err := json.Marshal(registration)
	if err != nil {
		return nil, err
	}
	login, err := http.NewRequestWithContext(r.Context(), "POST", backend+"/auth/login", bytes.NewReader(body))
	if err != nil {
		return nil, err
	}
	forwarded(login)
	login.Header.Set("Origin", "https://"+host)
	login.Header.Set("Content-Type", "application/json")
	auth, err := s.RoundTripper.RoundTrip(login)
	if err != nil {
		return nil, err
	}
	defer auth.Body.Close()
	for _, cookie := range auth.Cookies() {
		if auth.StatusCode == 200 && cookie.Name == "crypt_session" && cookie.Secure && cookie.HttpOnly {
			retry := r.Clone(r.Context())
			retry.Body = nil
			retry.Header.Del("Cookie")
			retry.AddCookie(cookie)
			info, err := s.RoundTripper.RoundTrip(retry)
			if err == nil {
				info.Header.Add("Set-Cookie", cookie.String())
			}
			return info, err
		}
	}
	return nil, errors.New("Crypt did not issue a browser session")
}

func main() {
	const socket = "web/bridge.sock"
	if err := os.Remove(socket); err != nil && !os.IsNotExist(err) {
		log.Fatal(err)
	}
	listener, err := net.Listen("unix", socket)
	if err != nil {
		log.Fatal(err)
	}
	proxy := &httputil.ReverseProxy{
		Transport: sessions{&http.Transport{ResponseHeaderTimeout: 30 * time.Second}},
		Rewrite: func(p *httputil.ProxyRequest) {
			r := p.Out
			r.URL.Scheme, r.URL.Host = "http", "127.0.0.1:52732"
			forwarded(r)
			r.Header.Del("Via")
			r.Header.Del("Authorization")
			r.Header.Del("Cookie")
			if cookie, err := p.In.Cookie("crypt_session"); err == nil {
				r.AddCookie(cookie)
			}
		},
	}
	server := http.Server{Handler: proxy, ReadHeaderTimeout: 5 * time.Second}
	log.Fatal(server.Serve(listener))
}
