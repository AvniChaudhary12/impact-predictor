"""Web dashboard: rank the functions to test, then verify by running them."""
import subprocess
import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent


def run(script, old, new, cwd):
    done = subprocess.run([sys.executable, str(ROOT / script), str(old), str(new)],
                          cwd=cwd, capture_output=True, text=True)
    st.code(done.stdout + done.stderr)
    return done.returncode == 0


st.title("Impact Predictor")
st.caption("Change your code, then see what to test first.")
old = ROOT / st.text_input("Old code folder", "old_code")
new = ROOT / st.text_input("New code folder", "new_code")

if st.button("Analyse"):
    if not old.is_dir() or not new.is_dir():
        st.error("Folder not found.")
        st.stop()
    st.subheader("1. Test order (ML ranking)")
    run("rank.py", old, new, ROOT)

    work = ROOT / "work" / f"check_{old.name}_{new.name}"
    work.mkdir(parents=True, exist_ok=True)
    st.subheader("2. Verification (old vs new behaviour)")
    with st.spinner("Generating inputs with local AI..."):
        ready = run("ai_inputs.py", old, new, work)
    if ready:
        run("check_all.py", old, new, work)

if (ROOT / "results.png").exists():
    st.subheader("Model results")
    st.image(str(ROOT / "results.png"))
