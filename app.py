"""ClaimCheck: the page around the four steps, and which one is shown."""
import logging

import streamlit as st

import pages
import session
import view
from strings import TEXTS
from texts import pick, t

log = logging.getLogger(__name__)


session.start()
lang, step = session.language(), session.current_step()
st.set_page_config(page_title=f"{t(f'step_{step}', lang)} – ClaimCheck", page_icon=":material/car_crash:", layout="wide")
st.html(f"<style>{view.asset('style.css')}</style>")

with st.container(key="top", horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
    st.html(view.header(lang))
    with st.container(key="steps", horizontal=True, width="content"):
        for name in session.STEPS:
            st.button(t(f"step_{name}", lang), key=f"nav_{name}", type="tertiary", on_click=session.go, args=(name,))
    st.segmented_control(t("language", lang), list(session.LANGUAGES), key="lang", required=True, label_visibility="collapsed")

say, problems = "", []
with st.container(key="main"):
    try:
        say, problems = pages.STEPS[step](lang)
    except Exception:  # Streamlit's own rerun and stop signals are not Exceptions, so they pass
        log.exception("The %s step failed", step)
        st.html(f'<div class="cc-errors" role="alert"><p>{t("err_unexpected", lang)}</p></div>')
with st.container(key="footer"):
    st.html(view.note(t("disclaimer", lang)))

st.html(f"<script>{view.asset('page.js')}</script>", unsafe_allow_javascript=True)
visit, target = session.arrive(step)
st.html(view.marker(lang=lang, step=step, visit=visit, focus=target, say=say, steps=t("steps", lang), busy=t("busy", lang),
                    help=pick(TEXTS["help_for"], lang), upload=pick(TEXTS["upload_for"], lang),
                    problems=" ".join(field for field, _ in problems)))
