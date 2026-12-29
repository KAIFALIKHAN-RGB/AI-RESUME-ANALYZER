"""Keep only the current successful result in the user's session."""
import hashlib


def input_key(filename, data, jd):
    digest = hashlib.sha256(data).hexdigest()
    return filename, digest, hashlib.sha256(jd.strip().encode()).hexdigest()


def sync_result(state, key, consent):
    """Invalidate stale results when inputs change or consent is withdrawn."""
    if not consent or key is None or state.get("analysis_key") != key:
        state.pop("analysis_result", None)
        state.pop("analysis_key", None)
    return state.get("analysis_result")


def analyze_once(state, key, consent, run):
    if not consent or key is None:
        sync_result(state, key, consent)
        raise ValueError("Consent and a resume are required.")
    result = sync_result(state, key, consent)
    if result is None:
        result = run()
        state["analysis_key"] = key
        state["analysis_result"] = result
    return result
