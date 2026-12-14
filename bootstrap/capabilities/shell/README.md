# Shell capability

Native mise owns `.zshenv`, `.zprofile`, `.zshrc`, the static Starship configuration, and work's `cleanh` helper. It preserves the existing `~/.zshenv.local` and `~/.zshrc.local` extension points and does not own those private work templates.

no9-type-s runs Omarchy's own bash instead: `~/.bashrc` follows `/etc/skel/.bashrc`, sourcing Omarchy's rc chain from the package before the personal additions, `~/.inputrc` adds one readline binding, and `XDG_CONFIG_HOME` is set for the whole session through uwsm's `env.d`.

Run `mise run shell` (or `mise run shell --check`) on a registered host. Check mode uses no credentials and substitutes an inert value while previewing the private work `.zshenv`; it never prints a token. Apply on work resolves `SOURCEGRAPH_TOKEN`, `GITLAB_ACCESS_TOKEN`, `BITBUCKET_TOKEN`, `ANTHROPIC_AUTH_TOKEN` (exported as `GENAIHUB_API_KEY` for Codex and `GENAI_HUB_API_KEY` for web search), and the work-scoped sudo credential through `fnox-host`, then renders the mode-0600 `.zshenv` atomically, authenticating each sudo call through askpass. Personal and pod042 runs do not resolve work credentials.

Shell software remains owned by the existing Brewfile/base/operator capabilities. This capability only renders configuration.

## Work TLS trust

IT and Zscaler install the corporate roots in the System keychain, and nothing else on the work Mac is kept current. Each client reaches the keychain the way it supports:

- Node reads it with `NODE_USE_SYSTEM_CA=1`, uv with `UV_SYSTEM_CERTS=1`, and Go tools such as glab and Apple's curl read it natively.
- OpenSSL clients that cannot, mise's prebuilt Python and `requests`, get `SSL_CERT_FILE` and `REQUESTS_CA_BUNDLE` pointing at Homebrew's `ca-certificates` bundle. Its post-install exports the keychain's TLS-trusted roots, and `mise run mac-apps` reruns that post-install so a root IT adds between Mozilla releases still arrives.
- Colima's VM gets the same roots through a Lima `caCerts` override at `~/.colima/_lima/_config/override.yaml`, rendered from the keychain by `files/lima_ca_override.py` and applied by cloud-init on every VM start. A container trusts them by mounting the VM's `/etc/ssl/certs/ca-certificates.crt`.

The variables live in the private `~/.zshenv.local`.

This repo's environment uses mise. Direnv remains installed and its shell hook activates environments for external projects that use it. The tmux wrapper clears both mise and direnv project environments before starting tmux.
