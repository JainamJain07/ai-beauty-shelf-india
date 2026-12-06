# AI Shelf Index: Streamlit dashboard

## Run it on your computer
From the project folder (the one that contains `dashboard`, `data`, `powerbi`):

```
pip install -r requirements.txt
streamlit run dashboard/app.py
```
It opens at http://localhost:8501

## Put it online for free (Streamlit Community Cloud)
1. Push this project folder to a public GitHub repo (keep `dashboard/`, `powerbi/data/`, `.streamlit/` and `requirements.txt`).
2. Go to share.streamlit.io, sign in with GitHub, click **Create app**.
3. Pick your repo, branch `main`, main file path `dashboard/app.py`, then **Deploy**.
4. Put the link it gives you on your CV, portfolio site and LinkedIn post.

## Pages
Overview · AI vs AI · Categories · Web vs memory · Answer explorer · Method.
Every chart reacts to the filters at the top (apps, language, category, search mode), and **Export CSV** downloads the filtered answers.

The dashboard reads the tidy tables in `powerbi/data/`, which `src/build_powerbi.py` creates.
