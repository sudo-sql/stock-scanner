DARK_WORKSTATION_CSS = """
<style>
:root {
    --bg: #090c10;
    --panel: #10161d;
    --panel-2: #151c24;
    --line: #27313d;
    --text: #e7edf4;
    --muted: #8fa0b4;
    --green: #23c983;
    --red: #ff5d6c;
    --amber: #eebf4d;
    --blue: #42a5ff;
}

.stApp {
    background: var(--bg);
    color: var(--text);
}

[data-testid="stSidebar"] {
    background: #0c1117;
    border-right: 1px solid var(--line);
}

[data-testid="stSidebar"] * {
    color: var(--text);
}

.scanner-header {
    border-bottom: 1px solid var(--line);
    margin-bottom: 1rem;
    padding-bottom: 0.75rem;
}

.scanner-header h1 {
    color: var(--text);
    font-size: 1.6rem;
    font-weight: 700;
    letter-spacing: 0;
    margin: 0;
}

.scanner-header p {
    color: var(--muted);
    font-size: 0.92rem;
    margin: 0.25rem 0 0;
}

.metric-strip {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 0.6rem;
    margin: 0.75rem 0 1rem;
}

.metric-tile {
    background: var(--panel);
    border: 1px solid var(--line);
    border-radius: 8px;
    padding: 0.8rem;
}

.metric-tile small {
    color: var(--muted);
    display: block;
    font-size: 0.72rem;
    letter-spacing: 0;
}

.metric-tile strong {
    color: var(--text);
    display: block;
    font-size: 1rem;
    margin-top: 0.2rem;
}

.reason-panel {
    background: var(--panel);
    border: 1px solid var(--line);
    border-radius: 8px;
    padding: 1rem;
}

.reason-panel h3 {
    color: var(--text);
    font-size: 1rem;
    margin: 0 0 0.6rem;
}

.reason-panel li {
    color: var(--text);
    margin-bottom: 0.45rem;
}

.status-buy {
    color: var(--green);
    font-weight: 700;
}

.status-sell {
    color: var(--red);
    font-weight: 700;
}

.status-hold {
    color: var(--amber);
    font-weight: 700;
}

div[data-testid="stDataFrame"] {
    border: 1px solid var(--line);
    border-radius: 8px;
}

.stButton > button,
.stDownloadButton > button {
    border-radius: 7px;
    border: 1px solid var(--line);
    background: #17202a;
    color: var(--text);
    font-weight: 600;
}

.stButton > button:hover {
    border-color: var(--blue);
    color: #ffffff;
}

.stTextInput input,
.stNumberInput input,
.stSelectbox div[data-baseweb="select"] > div {
    background: #0e141b;
    border-color: var(--line);
    color: var(--text);
}

label, .stMarkdown, .stCaption {
    color: var(--text);
}

@media (max-width: 900px) {
    .metric-strip {
        grid-template-columns: repeat(2, minmax(0, 1fr));
    }
}
</style>
"""
