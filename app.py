from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

st.set_page_config(page_title="Summer 2027 internships", page_icon="💼")

TODAY = pd.Timestamp(datetime.now(ZoneInfo("America/Los_Angeles")).date())


COMMUTES = {"Easy": "Easy", "Possible": "Possible", "Remote": "None, remote", "Check": "Not confirmed", "Hard": "Hard"}


def load():
    df = pd.read_csv(Path(__file__).with_name("listings.csv"), dtype=str, keep_default_na=False)
    df["deadline"] = pd.to_datetime(df["deadline"].replace("", None))
    df["last_seen"] = pd.to_datetime(df["last_seen"].replace("", None))
    df["areas"] = df["interest_area"].str.split("; ")
    df["remote"] = df["work_mode"].eq("Remote")
    return df


def day(d):
    return f"{d:%B} {d.day}, {d.year}"


def deadline_text(d, opens):
    if opens:
        return f"Applications open in {opens}"
    if pd.isna(d):
        return "No deadline listed"
    left = (d - TODAY).days
    if left < 0:
        return f"Deadline passed ({day(d)})"
    when = "today" if left == 0 else "tomorrow" if left == 1 else f"in {left} days"
    return f"Closes {when} ({day(d)})"


def seen_text(d):
    if pd.isna(d):
        return "Last seen date unknown"
    age = (TODAY - d).days
    ago = "today" if age <= 0 else "1 day ago" if age == 1 else f"{age} days ago"
    return f"Last seen {ago} ({day(d)})"


def text(s):
    """Show spreadsheet text literally; $ would otherwise start a formula."""
    return s.replace("$", "\\$")


df = load()

st.title("Summer 2027 internships")
st.write("Roles in the Portland area, elsewhere in Oregon, and remote. Chosen for economics students.")
st.info("These listings may have closed since they were last seen. Check the posting before applying.")

areas = st.multiselect("Interest", sorted({a for row in df["areas"] for a in row}), placeholder="All interests")
places = st.multiselect("Location", sorted(df["location"].unique()), placeholder="All locations")
commutes = st.multiselect(
    "Transit commute from Portland", list(COMMUTES), format_func=COMMUTES.get, placeholder="All commutes"
)
c1, c2, c3 = st.columns(3)
remote_only = c1.checkbox("Remote only")
dated_only = c2.checkbox("Has a deadline")
show_past = c3.checkbox("Show past deadlines")
order = st.radio("Sort by", ["Best fit", "Deadline"], horizontal=True)

view = df
if areas:
    view = view[view["areas"].apply(lambda row: bool(set(row) & set(areas)))]
if places:
    view = view[view["location"].isin(places)]
if commutes:
    view = view[view["commute"].isin(commutes)]
if remote_only:
    view = view[view["remote"]]
if dated_only:
    view = view[view["deadline"].notna()]
if not show_past:
    view = view[~(view["deadline"] < TODAY)]
view = view.assign(rank=view["priority"].astype(int))
view = view.sort_values(["deadline", "rank"] if order == "Deadline" else "rank", na_position="last")

st.caption(f"Showing {len(view)} of {len(df)} listings")
if view.empty:
    st.write("No listings match. Try removing a filter.")

for r in view.itertuples():
    with st.container(border=True):
        st.subheader(text(r.title), anchor=False)
        st.write(text(f"{r.company} · {r.location}"))
        st.write(f"**{deadline_text(r.deadline, r.opens)}**")
        st.write(f"Transit commute: **{COMMUTES[r.commute]}**. {text(r.commute_note)}")
        st.write(seen_text(r.last_seen))
        st.write(text(f"Pay: {r.pay}"))
        if r.caveats:
            st.write(text(f"Note: {r.caveats}"))
        with st.expander("Eligibility and details"):
            for label, value in [
                ("Interest", r.interest_area),
                ("Work setup", r.work_mode),
                ("Major", r.economics_fit),
                ("Eligibility", r.eligibility),
                ("Work authorization", r.work_authorization),
                ("Status when last seen", r.status_evidence),
            ]:
                st.write(f"**{label}:** {text(value)}")
        st.link_button("Open employer posting" if r.link_type == "Employer" else "Open listing (job board)", r.link)
