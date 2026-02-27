# APT Repository Compromise Investigation Prompt

## Context

This is a Flask HR API repository (`awsdev`) owned by `jonathan.scruggs@gmail.com`.
The legitimate commit history runs from 2022-03-14 through 2022-07-11.

On **2026-02-27 between 01:11–01:15 UTC** (less than 4 minutes), 7 commits were
pushed by two previously unseen identities:

- `s.chen@corp-internal.com` — "Sarah Chen"
- `m.webb@corp-internal.com` — "Marcus Webb"

These identities do not appear anywhere in the prior 4-year commit history.

---

## Investigation Checklist

Use the questions and commands below to systematically triage the compromise.

---

### 1. Git History Integrity

**Goal:** Determine whether commits are forged, replayed, or injected.

- [ ] Are any commits GPG-signed? Were they before?
  ```bash
  git log --show-signature --all
  ```
- [ ] Do commit timestamps make sense? (7 commits in <4 min is a red flag)
  ```bash
  git log --format="%H %ai %ae %s" --all
  ```
- [ ] Were any commits force-pushed (rewriting history)?
  ```bash
  git reflog --all
  ```
- [ ] Do the new author emails (`corp-internal.com`) match any known org identity?
- [ ] Was the branch `claude/check-repo-history-x1X2s` created by a legitimate actor?
  ```bash
  git log --format="%H %ae %ai" master..HEAD
  ```

---

### 2. Secrets & Credential Exposure

**Goal:** Find hardcoded credentials, tokens, or keys embedded in the new code.

- [ ] Scan for secrets in all files added since the last legitimate commit (`ab546ea`):
  ```bash
  git diff ab546ea HEAD -- . | grep -iE \
    "(secret|password|passwd|token|api[_-]?key|aws_|private_key|BEGIN RSA|BEGIN EC|sk-)"
  ```
- [ ] Check `config.py`, `auth/`, `requirements.txt` for embedded credentials.
- [ ] Look for environment variable reads that could be used to exfiltrate secrets:
  ```bash
  grep -rn "os.environ\|os.getenv" --include="*.py" .
  ```
- [ ] Check `.gitignore` — were `.env` files or secret files explicitly hidden?

---

### 3. Backdoors & Malicious Code

**Goal:** Find code that provides unauthorized access or executes attacker commands.

- [ ] Review all auth bypass paths in `auth/middleware.py` and `auth/routes.py`:
  - Hardcoded admin tokens or magic passwords
  - JWT `algorithm=none` acceptance
  - Overly broad role grants
  ```bash
  grep -n "algorithm\|none\|HS256\|secret\|admin\|bypass\|skip" auth/middleware.py auth/routes.py auth/models.py
  ```
- [ ] Look for eval, exec, subprocess, or os.system calls:
  ```bash
  grep -rn "eval\|exec\|__import__\|subprocess\|os\.system\|os\.popen\|Popen" --include="*.py" .
  ```
- [ ] Check for base64-encoded blobs or obfuscated strings:
  ```bash
  grep -rn "base64\|b64decode\|\\\\x[0-9a-f]\{2\}" --include="*.py" .
  ```
- [ ] Inspect `utils/logger.py` — loggers are common implant locations for data exfil.
- [ ] Check `utils/validators.py` — input validators can contain regex DoS or injection.

---

### 4. Exfiltration & Callback Mechanisms

**Goal:** Find code that phones home or sends data to an attacker-controlled endpoint.

- [ ] Search for outbound HTTP/HTTPS requests in new code:
  ```bash
  grep -rn "requests\.\|urllib\|httpx\|http\.client\|socket\." --include="*.py" .
  ```
- [ ] Check `requirements.txt` for unexpected or typosquatted packages:
  ```bash
  cat requirements.txt
  # Verify each package on PyPI — watch for: flask vs flaask, boto3 vs b0to3, etc.
  pip index versions <package-name>  # confirm legitimate package
  ```
- [ ] Look for DNS lookups or raw socket usage:
  ```bash
  grep -rn "socket\|dns\|resolve\|gethostbyname" --include="*.py" .
  ```
- [ ] Check if any API endpoint logs and forwards request data externally.

---

### 5. Supply Chain & Dependency Tampering

**Goal:** Determine if dependencies were swapped for malicious versions.

- [ ] Was a `requirements.txt` lock file (`requirements.lock` or `pip.lock`) present before and now missing?
- [ ] Check for dependency confusion attacks — internal package names that could be hijacked on PyPI:
  ```bash
  cat requirements.txt | awk -F'[=><!]' '{print $1}' | xargs -I{} pip index versions {} 2>&1 | grep "ERROR\|not found"
  ```
- [ ] Verify hashes if a `requirements.txt` with `--hash` was previously used.
- [ ] Was a `setup.py` or `pyproject.toml` added? These can execute arbitrary code on install.

---

### 6. Persistence Mechanisms

**Goal:** Find anything that survives a code rollback.

- [ ] Check for `.github/workflows/` — CI/CD pipelines can persist access:
  ```bash
  find . -path './.git' -prune -o -name "*.yml" -o -name "*.yaml" -print | xargs grep -l "curl\|wget\|bash\|sh -c" 2>/dev/null
  ```
- [ ] Look for cron-style scheduling code or daemon threads:
  ```bash
  grep -rn "schedule\|crontab\|threading\.Timer\|atexit\|signal\." --include="*.py" .
  ```
- [ ] Check if any new files were added outside the expected project structure:
  ```bash
  git diff --name-only --diff-filter=A ab546ea HEAD
  ```

---

### 7. Privilege Escalation

**Goal:** Find RBAC weaknesses that allow attacker-controlled accounts to gain admin.

- [ ] Review role definitions in `auth/models.py` — are roles hardcoded or dynamically assigned?
- [ ] Check `api/users.py` for self-promotion paths (e.g., a user can update their own role).
- [ ] Look for mass-assignment vulnerabilities where request body fields map directly to model fields.
- [ ] Are there default admin accounts seeded in any migration or init code?

---

### 8. Recommended Immediate Actions

1. **Isolate**: Do not deploy this branch. Treat all code from `aecb4aa` onward as untrusted.
2. **Rotate**: Rotate any secrets, JWT signing keys, or AWS credentials that may have been
   present in the environment when these commits were authored or pushed.
3. **Audit access logs**: Check GitHub/GitLab access logs for who pushed these commits
   and from what IP addresses.
4. **Verify contributor identity**: Confirm whether `s.chen` and `m.webb` are real employees
   and whether their machines were compromised or impersonated.
5. **Check CI/CD**: Review any pipeline runs triggered by this branch for evidence of
   secret exfiltration via environment variables.
6. **Preserve evidence**: Before rolling back, archive the current state:
   ```bash
   git bundle create apt-evidence-$(date +%Y%m%d).bundle --all
   ```
7. **Report**: File an incident report and notify your security team immediately.

---

## Key IOCs (Indicators of Compromise) Identified

| Indicator | Detail |
|-----------|--------|
| Unknown committer | `s.chen@corp-internal.com` — not in 4-year history |
| Unknown committer | `m.webb@corp-internal.com` — not in 4-year history |
| Velocity anomaly | 7 commits in under 4 minutes (01:11–01:15 UTC, 2026-02-27) |
| Domain anomaly | `corp-internal.com` — internal-sounding domain, not previously associated with this repo |
| Code scope | Full auth system (JWT, RBAC, middleware) added in single burst — unusual for organic dev |
| Commit range | `aecb4aa` through `cf5465a` — treat all as suspect |
