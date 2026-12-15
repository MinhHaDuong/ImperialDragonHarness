# Codex review history and the local Pi endpoint

After PR #2749, the first live inventory found 17 eligible Codex threads across eight IDH reviews. The author requested archival of the backlog. The native archive and the decompressed private backup matched the original SHA-256 digest for every archived thread. The active set lost exactly those 17 threads. One seat in PR #2731 lacked a successful report and stayed active with its transcript unchanged.

The Pi review in PR #2749 failed to connect. On Padme the provider used the host's mesh address while Basalt listened on loopback alone. Two isolated Pi runs used the same Qwen model and prompt. The mesh address returned ECONNREFUSED and loopback returned OK. The author requested the correction. Only the local provider URL changed. A subsequent run with the installed configuration returned OK.
