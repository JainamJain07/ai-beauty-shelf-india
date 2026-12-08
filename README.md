# ✦ AI Brand Visibility Tracker: Indian Beauty Market

### Which Indian beauty brands does AI recommend?

**Shoppers now ask ChatGPT "best sunscreen for oily skin under ₹500" instead of searching Google. The AI's answer has become the new store shelf.**
This project measures which brands win that shelf in India, across **ChatGPT, Claude, Gemini and Perplexity**.

[![Live dashboard](https://img.shields.io/badge/Live_dashboard-Streamlit-FF4F8B?style=for-the-badge&logo=streamlit&logoColor=white)](https://YOUR-APP.streamlit.app)
![Power BI](https://img.shields.io/badge/Power_BI-Dashboard-F2C811?style=for-the-badge&logo=powerbi&logoColor=black)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Plotly](https://img.shields.io/badge/Plotly-Charts-8B5CF6?style=for-the-badge&logo=plotly&logoColor=white)

![Overview](docs/images/overview.png)

---

## 🔎 Key findings

| | Finding | Number |
|---|---|---|
| 🏆 | **Minimalist owns the AI shelf.** It is the #1 brand on all 4 apps. | Mentioned in **42.5%** of answers, **2.4×** the next brand (The Derma Co, 18.0%) |
| 🇮🇳 | **Home-grown brands win.** | **61%** of brand mentions are Indian brands, 32% global, only **4%** K-beauty |
| 🤖 | **The apps rarely agree.** For the same question, two apps share only a small part of their shortlist. | **20–35%** brand overlap between any two apps |
| 🌐 | **Web search changes the answer.** Apps that search favour newer D2C brands. | Deconstruct is in **28%** of ChatGPT's answers vs **0%** of Claude's |
| 🛒 | **The new SEO is listicles and shops.** | Of 629 cited links: **64%** blogs & listicles, **23%** shopping sites, **13%** brands' own sites |

**Category winners:** Serum → Minimalist (92%) · Makeup → Maybelline (77%) · Acne → Minimalist (70%) · Sunscreen → Re'equil (37%) · Haircare → Mamaearth (29%)

---

## 📊 Dashboard

An interactive dashboard in two versions: **Streamlit** (live link) and **Power BI** (`.pbip` project). Every chart reacts to the filters: AI app, language (English / Hinglish), category and search mode.

| Page | What it shows |
|---|---|
| **Overview** | KPIs, top 10 brands, brand origin, shortlist length per app, key findings |
| **AI vs AI** | Each app's top pick, brand × app heatmap, how much the apps agree |
| **Categories** | Winner in each category, brand × category heatmap, zoom into any category |
| **Web vs memory** | Brands that gain or lose when the AI searches the web, which websites get cited |
| **Answer explorer** | Pick any question and compare all 4 apps' answers side by side |
| **Method** | How the data was collected, data quality, limitations |

<details open>
<summary><b>AI vs AI</b></summary>

![AI vs AI](docs/images/ai_vs_ai.png)
</details>

<details>
<summary><b>Categories</b></summary>

![Categories](docs/images/categories.png)
</details>

<details>
<summary><b>Web vs memory</b></summary>

![Web vs memory](docs/images/web_vs_memory.png)
</details>

<details>
<summary><b>Answer explorer</b></summary>

![Answer explorer](docs/images/answer_explorer.png)
</details>

---

## 🧪 How it works

```mermaid
flowchart LR
    A["100 shopper questions<br/>8 categories · 20 in Hinglish"] --> B["Asked to 4 AI apps<br/>ChatGPT · Claude · Gemini · Perplexity"]
    B --> C["400 answers<br/>products + cited links"]
    C --> D["Brand extraction<br/>dictionary with aliases"]
    D --> E["Metrics<br/>mention rate · #1 pick · overlap · origin"]
    E --> F["Streamlit dashboard"]
    E --> G["Power BI dashboard"]
```

1. **Questions.** 100 realistic Indian shopper questions across sunscreen, moisturiser, face wash, serum, acne, makeup, haircare and general skincare. They vary by skin type, budget (₹), weather (humid, monsoon, winter) and skin tone. 20 are in Hinglish.
2. **Collection.** Each question asked once to ChatGPT, Claude, Gemini and Perplexity in their consumer apps (Dec 2026), giving 400 answers.
3. **Extraction.** Every recommended product mapped to its brand with a hand-built dictionary of names, aliases and spellings (e.g. "Lakme" / "Lakmé", "Ponds" / "Pond's"). **100%** of 1,602 products matched to 183 brands.
4. **Metrics.**
   - **Mention rate:** share of answers that mention a brand, counted once per answer, so apps with longer lists don't win unfairly.
   - **#1-pick rate:** share of answers where the brand is recommended first.
   - **Brand overlap:** Jaccard similarity of two apps' brand lists for the same question.
   - **Origin share, web vs memory gap and citation sources.**

**Data quality:** 400/400 answers present, no duplicates; **99.9%** of extracted brands verified to appear in the answer text.

---

## 🗂️ Repository structure

```
├── dashboard/
│   └── app.py                  # Streamlit dashboard
├── powerbi/
│   ├── BeautyAI.pbip           # open this in Power BI Desktop
│   ├── BeautyAI.Report/        # report pages (PBIR)
│   ├── BeautyAI.SemanticModel/ # data model + DAX measures (TMDL)
│   └── data/                   # tidy tables used by both dashboards
├── data/
│   ├── raw/                    # answers copied from each AI app
│   ├── questions.csv           # the 100 questions with tags
│   ├── brands.csv              # brand dictionary (aliases, origin)
│   ├── answers.csv, mentions.csv
│   └── analysis/               # leaderboard, agreement, origin, citations
├── src/
│   ├── merge_and_extract.py    # merge apps + extract brands
│   ├── analyze.py              # compute all metrics
│   └── build_powerbi.py        # generate the Power BI project
├── .streamlit/config.toml
└── requirements.txt
```

---

## ▶️ Run it yourself

```bash
pip install -r requirements.txt
streamlit run dashboard/app.py
```

To rebuild everything from the raw answers:

```bash
python src/merge_and_extract.py   # brands from 400 answers
python src/analyze.py             # metrics -> data/analysis/
python src/build_powerbi.py       # tidy tables + Power BI project
```

**Power BI:** open `powerbi/BeautyAI.pbip` in Power BI Desktop and click **Refresh**. If the data isn't found, go to Transform data → Edit parameters and set **DataFolder** to your `powerbi/data` folder.

---

## 🛠️ Tech stack

**Python** (pandas) · **Streamlit** · **Plotly** · **Power BI** (DAX, TMDL, PBIR) · **Data modelling** (star schema: questions, apps, brands, answers, mentions, citations)

---

## ⚠️ Limitations

- Each question was asked **once** per app; AI answers vary between runs.
- Questions were asked in batches of 10 per chat to save time.
- ChatGPT and Perplexity **searched the web**; Claude and Gemini **answered from memory**. This is shown as a finding, not hidden.
- The Hinglish sample is small (20 questions), so language differences are indicative only.
- Consumer-app answers can change over time; results reflect December 2026.

---

## 👤 Author

**Jainam Jain**: [GitHub](https://github.com/JainamJain07) · [LinkedIn](https://www.linkedin.com/in/YOUR-LINKEDIN)

If you work in beauty, D2C or marketing analytics and found this useful, I'd love to hear from you.
