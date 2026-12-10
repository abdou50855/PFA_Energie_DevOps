import streamlit as st
import streamlit.components.v1 as components
import requests
import pandas as pd
import plotly.express as px
import time
from fpdf import FPDF
import datetime
import os
import html

# Configuration de la page
st.set_page_config(page_title="Dashboard Énergie", page_icon="⚡", layout="wide", initial_sidebar_state="expanded")

# --- FONCTION DE GÉNÉRATION DE RECOMMANDATIONS IA ---
def generer_recommandations(df_pics, df_raw):
    if df_pics is None or df_pics.empty:
        return "Aucun pic à analyser pour le moment."
    
    df_unique = df_pics.drop_duplicates(subset=['date', 'zone'])
    top_pics = df_unique.nlargest(3, 'consommation')
    
    recommandations = ["🤖 **Recommandations de l'IA pour réduire la consommation :**\n"]
    
    for index, row in top_pics.iterrows():
        zone = row['zone']
        type_energie = row['type_energie'] if 'type_energie' in row else "Énergie"
        conso = row['consommation']
        date = row['date']
        
        if type_energie.lower() in ['electrique', 'électrique']:
            conseil = f"Le pic du **{date}** dans la **Zone {zone}** ({conso:,.0f} kWh) est principalement d'origine électrique. **Recommandation :** Il est conseillé d'installer des capteurs de pointe pour décaler les usages non-essentiels (chauffage/climatisation) en heures creuses, ou d'envisager l'installation de panneaux solaires sur cette zone."
        else:
            conseil = f"Le pic du **{date}** dans la **Zone {zone}** ({conso:,.0f} kWh) concerne l'énergie de type **{type_energie}**. **Recommandation :** Vérifier les équipements lourds de cette zone et planifier une maintenance préventive pour éviter les surchauffes ou les fuites."
        
        recommandations.append(f"- {conseil}")
    
    recommandations.append("\n💡 *Ces conseils sont générés automatiquement par analyse des zones les plus énergivores lors des pics.*")
    return "\n".join(recommandations)

# --- ICONES ET COULEURS ---
ICONE_ECLAIR = '<svg viewBox="0 0 24 24" width="{s}" height="{s}" fill="currentColor" aria-hidden="true"><path d="M13.2 2 4.5 13.4h5.8L9.2 22l9.3-11.8h-6z"/></svg>'
COULEURS_ZONES = ["#1F3A5F", "#F5A524", "#2E86AB", "#3AAFA9", "#E4572E", "#8E7DBE",
                  "#7FB069", "#C97B84", "#5C6B7A", "#E9C46A", "#3D5A80", "#98C1D9"]
COULEURS_TYPE = {"Electrique": "#F5A524", "Électrique": "#F5A524", "Gaz": "#2563C9"}
MODEBAR_REMOVE = ['toImage', 'sendDataToCloud', 'zoom2d', 'pan2d', 'select2d', 'lasso2d',
                  'zoomIn2d', 'zoomOut2d', 'autoScale2d', 'resetScale2d']

# --- FONCTIONS DE STYLE ---
def style_fig(fig):
    fig.update_layout(
        margin=dict(t=56, b=24, l=24, r=24),
        font=dict(family="Figtree, system-ui, -apple-system, 'Segoe UI', sans-serif", size=13, color="#142033"),
        title=dict(font=dict(size=16, color="#142033"), x=0, xref="container", xanchor="left", pad=dict(l=24, t=20)),
        paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
        hoverlabel=dict(bgcolor="#0F1C2E", bordercolor="#0F1C2E", font=dict(color="#ffffff", size=12)),
        modebar=dict(remove=MODEBAR_REMOVE, bgcolor='rgba(0,0,0,0)'),
    )
    fig.update_xaxes(showgrid=False, zeroline=False, linecolor="#E1E6ED", automargin=True,
                     tickfont=dict(color="#5E6E82"), title_font=dict(color="#5E6E82", size=12))
    fig.update_yaxes(gridcolor="#EDF0F4", zeroline=False, showline=False, automargin=True,
                     tickfont=dict(color="#5E6E82"), title_font=dict(color="#5E6E82", size=12))
    return fig

def injecter_css():
    st.markdown("""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500;12..96,700;12..96,800&family=Figtree:wght@400;500;600;700&display=swap');

        :root {
            --ink: #0F1C2E;  --ink-2: #17283D;  --ink-line: #27394F;
            --canvas: #F2F4F7;  --surface: #FFFFFF;  --line: #E1E6ED;
            --text: #142033;  --muted: #5E6E82;
            --amber: #F5A524;  --amber-soft: #FEF3DC;  --blue: #2563C9;  --green: #0E8A7D;
            --font-ui: 'Figtree', system-ui, -apple-system, 'Segoe UI', sans-serif;
            --font-display: 'Bricolage Grotesque', 'Figtree', system-ui, sans-serif;
        }

        #MainMenu, footer, [data-testid="stToolbar"], [data-testid="stDecoration"], [data-testid="stStatusWidget"] { visibility: hidden; }
        header[data-testid="stHeader"] { background: transparent; }

        .stApp { background-color: var(--canvas); color: var(--text); font-family: var(--font-ui); }
        .stApp p, .stApp li, .stApp label, .stApp input, .stApp textarea, .stApp button,
        .stApp [data-testid="stMarkdownContainer"] { font-family: var(--font-ui); }
        [data-testid="stMainBlockContainer"], .block-container { max-width: 1240px; padding-top: 2.2rem; padding-bottom: 4rem; }

        .stApp h1, .stApp h2, .stApp h3 { font-family: var(--font-display); color: var(--text); letter-spacing: -0.015em; font-weight: 700; }
        .stApp h2 { font-size: 1.55rem; margin-top: 1.2rem; }
        .stApp h3 { font-size: 1.25rem; }
        hr { border-color: var(--line) !important; margin: 2rem 0 !important; }

        .hero-section {
            position: relative; overflow: hidden;
            background: var(--ink); border-radius: 20px; color: #fff;
            padding: 38px 42px; margin-bottom: 24px; min-height: 150px;
        }
        .hero-curve { position: absolute; right: 0; bottom: 0; width: 62%; height: 100%; pointer-events: none; }
        .hero-body { position: relative; z-index: 1; max-width: 640px; }
        .hero-title {
            display: flex; align-items: center; gap: 14px;
            font-family: var(--font-display); font-size: 2.5rem; font-weight: 800;
            letter-spacing: -0.02em; margin: 0; padding: 0; color: #ffffff !important; line-height: 1.1;
        }
        .hero-title .bolt { display: inline-flex; color: var(--amber); }
        .hero-subtitle { font-size: 1.05rem; color: #B7C3D3; margin: 12px 0 0 0; }
        .hero-subtitle b { color: #ffffff; font-weight: 600; }

        .kpi-container { display: grid; grid-template-columns: 1.5fr 1.3fr 0.95fr 1.3fr; gap: 16px; margin-bottom: 24px; }
        .kpi-card {
            background: var(--surface); border: 1px solid var(--line); border-radius: 16px; padding: 20px 22px;
            display: flex; flex-direction: column; gap: 10px; min-width: 0;
        }
        .kpi-title { display: flex; align-items: center; gap: 8px; color: var(--muted); font-size: 0.92rem; font-weight: 500; }
        .kpi-dot { width: 9px; height: 9px; border-radius: 50%; background: var(--amber); flex: none; }
        .kpi-value {
            font-family: var(--font-display); color: var(--text); font-size: 1.6rem; font-weight: 700;
            letter-spacing: -0.02em; line-height: 1.15; font-variant-numeric: tabular-nums;
        }
        .kpi-value .kpi-num { white-space: nowrap; }
        .kpi-value .kpi-unit { font-family: var(--font-ui); font-size: 0.95rem; font-weight: 500; color: var(--muted); letter-spacing: 0; }
        .kpi-value.kpi-small { font-size: 1.25rem; padding-top: 0.45rem; }

        div[data-testid="stPlotlyChart"] { background: var(--surface); border: 1px solid var(--line); border-radius: 16px; padding: 0; overflow: hidden; }
        [data-testid="stDataFrame"] { border: 1px solid var(--line); border-radius: 14px; overflow: hidden; background: var(--surface); }
        [data-testid="stAlert"], [data-testid="stAlertContainer"] { border-radius: 12px; }
        .reco-card { background: var(--surface); border: 1px solid var(--line); border-radius: 16px; padding: 22px 26px; margin: 12px 0 16px 0; line-height: 1.65; }
        .reco-card p, .reco-card li { max-width: 78ch; }
        [data-testid="stForm"] { background: var(--surface); border: 1px solid var(--line); border-radius: 18px; padding: 28px 30px; }
        [data-testid="stFileUploaderDropzone"] { background: var(--surface); border: 1.5px dashed #C3CCD9; border-radius: 14px; }

        [data-baseweb="input"], [data-baseweb="base-input"] { border-radius: 10px !important; }
        .stTextInput [data-baseweb="input"], .stTextInput [role="group"] { border: 1px solid #CDD5E0; background: #fff; border-radius: 10px; }
        .stTextInput [data-baseweb="input"]:focus-within, .stTextInput [role="group"]:focus-within { border-color: var(--ink) !important; box-shadow: 0 0 0 3px rgba(245, 165, 36, 0.35); }
        .stTextInput label p { font-weight: 600; color: var(--text); }

        button[data-testid^="stBaseButton-primary"] { background: var(--ink); color: #fff; border: 1px solid var(--ink); border-radius: 10px; padding: 0.6rem 1.4rem; font-weight: 600; transition: background 0.15s ease, box-shadow 0.15s ease; }
        button[data-testid^="stBaseButton-primary"]:hover { background: var(--ink-2); border-color: var(--ink-2); color: #fff; }
        button[data-testid^="stBaseButton-primary"] p { color: #fff; }
        button[data-testid^="stBaseButton-secondary"] { background: var(--surface); color: var(--text); border: 1px solid #CDD5E0; border-radius: 10px; padding: 0.55rem 1.3rem; font-weight: 600; transition: border-color 0.15s ease, background 0.15s ease; }
        button[data-testid^="stBaseButton-secondary"]:hover { border-color: var(--ink); background: #F8FAFC; color: var(--text); }

        .stTabs [data-baseweb="tab-list"] { gap: 6px; border-bottom: 1px solid var(--line); }
        .stTabs [data-baseweb="tab"] { background: transparent; padding: 10px 18px; border-radius: 0; color: var(--muted); font-weight: 600; }
        .stTabs [aria-selected="true"], .stTabs [aria-selected="true"] p { color: var(--ink) !important; background: transparent; }
        .stTabs [data-baseweb="tab-highlight"], .stTabs [class*="SelectionIndicator"] { background-color: var(--amber) !important; height: 3px; }

        [data-testid="stSidebar"] { background-color: var(--ink); border-right: 1px solid var(--ink-line); }
        [data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3,
        [data-testid="stSidebar"] p, [data-testid="stSidebar"] label { color: #E8EEF5 !important; }
        [data-testid="stSidebar"] h3 { font-size: 1rem; font-weight: 600; margin-top: 0.4rem; }
        [data-testid="stSidebar"] hr { border-color: var(--ink-line) !important; margin: 1.2rem 0 !important; }
        .side-brand { display: flex; align-items: center; gap: 12px; margin: 4px 0 22px 0; }
        .brand-mark { width: 38px; height: 38px; border-radius: 11px; background: var(--amber); color: var(--ink); display: inline-flex; align-items: center; justify-content: center; flex: none; }
        .brand-name { font-family: var(--font-display); font-size: 1.3rem; font-weight: 700; color: #fff; letter-spacing: -0.01em; }
        .user-card { display: flex; align-items: center; gap: 12px; padding: 12px 14px; margin-bottom: 10px; background: var(--ink-2); border: 1px solid var(--ink-line); border-radius: 12px; }
        .user-avatar { width: 36px; height: 36px; border-radius: 50%; background: #2A4160; color: #fff; flex: none; display: inline-flex; align-items: center; justify-content: center; font-weight: 700; font-size: 0.95rem; }
        .user-label { font-size: 0.78rem; color: #8FA1B7; line-height: 1.2; }
        .user-name { font-size: 0.98rem; color: #fff; font-weight: 600; line-height: 1.3; word-break: break-all; }
        .role-badge { display: inline-block; background: rgba(245, 165, 36, 0.14); border: 1px solid rgba(245, 165, 36, 0.45); color: #F7BE5B; padding: 6px 12px; border-radius: 999px; font-weight: 600; font-size: 0.82rem; margin-bottom: 12px; }
        
        [data-testid="stSidebar"] .stSelectbox label p { color: #B7C3D3 !important; font-weight: 500; }
        [data-testid="stSidebar"] .stSelectbox [data-baseweb="select"] > div, [data-testid="stSidebar"] .stSelectbox [data-baseweb="select"] > div > div { background-color: var(--ink-2) !important; border: 1px solid #33485F; border-radius: 10px; color: #fff !important; }
        [data-testid="stSidebar"] .stSelectbox div[data-baseweb="select"] span, [data-testid="stSidebar"] .stSelectbox div[data-baseweb="select"] div { color: #fff !important; font-weight: 600; }
        [data-testid="stSidebar"] .stSelectbox svg { fill: #B7C3D3; color: #B7C3D3; }
        [data-testid="stSidebar"] button[data-testid^="stBaseButton-secondary"] { background: transparent; border: 1px solid #3A4F68; color: #E8EEF5; }
        [data-testid="stSidebar"] button[data-testid^="stBaseButton-secondary"]:hover { background: var(--ink-2); border-color: #5B7391; }
        [data-testid="stSidebar"] button[data-testid^="stBaseButton-secondary"] p { color: #E8EEF5 !important; }

        @media (prefers-reduced-motion: reduce) { * { transition: none !important; animation: none !important; } }
        @media (max-width: 1100px) { .kpi-container { grid-template-columns: 1fr 1fr; } }
        @media (max-width: 700px) { .kpi-container { grid-template-columns: 1fr; } .hero-section { padding: 26px 22px; } .hero-title { font-size: 1.8rem; } }
        </style>
    """, unsafe_allow_html=True)

injecter_css()

# --- FONCTION PDF ---
def generer_rapport_pdf(annee_label, total_conso, moyenne_conso, df_filtre, df_pics=None, df_predict=None, df_benchmark=None, best_model_name=None, recommandations_ia=None):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 18)
    pdf.set_text_color(0, 51, 102)
    pdf.cell(0, 10, "Rapport d'Analyse - Consommation", ln=True, align='C')
    pdf.set_font("Helvetica", "I", 10)
    pdf.set_text_color(100, 100, 100)
    pdf.cell(0, 8, f"Généré le {datetime.datetime.now().strftime('%d/%m/%Y à %H:%M')}", ln=True, align='C')
    pdf.ln(5)
    
    pdf.set_font("Helvetica", "B", 14)
    pdf.set_text_color(0, 0, 0)
    pdf.cell(0, 10, "1. Informations Generales", ln=True)
    pdf.set_font("Helvetica", "", 12)
    pdf.cell(0, 8, f"Periode analysee : {annee_label}", ln=True)
    pdf.ln(2)
    
    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(0, 10, "2. Indicateurs Cles (KPI)", ln=True)
    pdf.set_font("Helvetica", "", 12)
    pdf.cell(0, 8, f"Consommation totale : {total_conso:,.2f} kWh", ln=True)
    pdf.cell(0, 8, f"Consommation moyenne : {moyenne_conso:,.2f} kWh", ln=True)
    pdf.ln(5)
    
    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(0, 10, "3. Visualisation des donnees", ln=True)
    try:
        conso_zone = df_filtre.groupby('zone')['consommation'].sum().reset_index()
        fig_zone = px.pie(conso_zone, names='zone', values='consommation', title="Consommation par Zone", color_discrete_sequence=px.colors.qualitative.Pastel)
        fig_zone.update_layout(plot_bgcolor='white', paper_bgcolor='white', font_color='black')
        fig_zone.write_image("temp_zone.png", width=600, height=400, scale=2)
        pdf.image("temp_zone.png", x=10, w=90)
        
        conso_type = df_filtre.groupby('type_energie')['consommation'].sum().reset_index()
        fig_type = px.bar(conso_type, x='type_energie', y='consommation', title="Consommation par Type")
        fig_type.update_layout(plot_bgcolor='white', paper_bgcolor='white', font_color='black')
        fig_type.update_traces(marker_color='#1f77b4')
        fig_type.write_image("temp_type.png", width=600, height=400, scale=2)
        pdf.image("temp_type.png", x=105, w=90)
        
        df_courbe = df_filtre.groupby('date')['consommation'].sum().reset_index()
        fig_line = px.line(df_courbe, x='date', y='consommation', title="Evolution de la consommation")
        fig_line.update_layout(plot_bgcolor='white', paper_bgcolor='white', font_color='black')
        fig_line.update_traces(line_color='#1f77b4')
        fig_line.write_image("temp_line.png", width=1000, height=400, scale=2)
        pdf.image("temp_line.png", x=15, w=180)
        
        os.remove("temp_zone.png")
        os.remove("temp_type.png")
        os.remove("temp_line.png")
    except Exception as e:
        pdf.cell(0, 8, "(Impossible de generer les graphiques.)", ln=True)
    
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(0, 10, "4. Pics de Consommation Detectes par l'IA", ln=True)
    pdf.set_font("Helvetica", "", 10)
    
    if df_pics is not None and not df_pics.empty:
        if 'date' in df_pics.columns: df_pics = df_pics.sort_values(by='date')
        pdf.cell(0, 8, f"L'IA a identifie {len(df_pics)} anomalie(s) :", ln=True)
        pdf.ln(2)
        pdf.set_fill_color(230, 230, 230)
        pdf.set_font("Helvetica", "B", 9)
        pdf.cell(22, 8, "Date", border=1, fill=True)
        pdf.cell(15, 8, "Zone", border=1, fill=True)
        pdf.cell(30, 8, "Conso (kWh)", border=1, fill=True)
        pdf.cell(20, 8, "Niveau", border=1, fill=True)
        pdf.cell(85, 8, "Explication", border=1, fill=True, ln=True)
        
        pdf.set_font("Helvetica", "", 8)
        for _, row in df_pics.head(15).iterrows():
            sev = str(row.get('Severite', '')).replace('🔴', '').replace('🟠', '').strip()
            exp = str(row.get('Explication', ''))[:60] + "..." if len(str(row.get('Explication', ''))) > 60 else str(row.get('Explication', ''))
            exp = exp.encode('latin-1', 'replace').decode('latin-1')
            pdf.cell(22, 8, str(row['date']), border=1)
            pdf.cell(15, 8, str(row['zone']), border=1)
            pdf.cell(30, 8, f"{row['consommation']:,.0f}", border=1)
            pdf.cell(20, 8, sev, border=1)
            pdf.cell(85, 8, exp, border=1, ln=True)
        if len(df_pics) > 15:
            pdf.cell(0, 8, f"... et {len(df_pics) - 15} autres pics (voir CSV).", ln=True)
    else:
        pdf.cell(0, 8, "Aucun pic detecte.", ln=True)

    if recommandations_ia:
        pdf.ln(5)
        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(0, 8, "Recommandations pour reduire la consommation :", ln=True)
        pdf.set_font("Helvetica", "", 10)
        texte_propre = recommandations_ia.replace("**", "").replace("🤖 ", "").replace("💡 ", "")
        pdf.multi_cell(0, 6, texte_propre.encode('latin-1', 'replace').decode('latin-1'))

    if df_benchmark is not None:
        pdf.add_page()
        pdf.set_font("Helvetica", "B", 14)
        pdf.cell(0, 10, "5. Benchmark des Modeles de Prediction", ln=True)
        pdf.set_font("Helvetica", "", 10)
        pdf.cell(0, 8, f"Le modele le plus performant selectionne est : {best_model_name}", ln=True)
        pdf.ln(4)
        
        pdf.set_fill_color(230, 230, 230)
        pdf.set_font("Helvetica", "B", 8)
        pdf.cell(35, 8, "Modele", border=1, fill=True)
        pdf.cell(45, 8, "MAE (Mean Abs. Error)", border=1, fill=True)
        pdf.cell(45, 8, "RMSE (Root Mean Sq. Error)", border=1, fill=True)
        pdf.cell(45, 8, "R2 (Coeff. Determination)", border=1, fill=True, ln=True)
        
        pdf.set_font("Helvetica", "", 8)
        for _, row in df_benchmark.iterrows():
            pdf.cell(35, 8, str(row['Modèle']), border=1)
            pdf.cell(45, 8, f"{row['MAE']:,.2f}", border=1)
            pdf.cell(45, 8, f"{row['RMSE']:,.2f}", border=1)
            pdf.cell(45, 8, f"{row['R2']:.4f}", border=1, ln=True)

    if df_predict is not None and not df_predict.empty:
        pdf.add_page()
        pdf.set_font("Helvetica", "B", 14)
        pdf.cell(0, 10, "6. Previsions de Consommation (30 prochains jours)", ln=True)
        pdf.set_font("Helvetica", "", 10)
        pdf.ln(2)
        pdf.set_fill_color(230, 230, 230)
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(40, 8, "Date", border=1, fill=True)
        pdf.cell(50, 8, "Consommation Predite (kWh)", border=1, fill=True, ln=True)
        
        pdf.set_font("Helvetica", "", 10)
        for _, row in df_predict.head(15).iterrows():
            pdf.cell(40, 8, str(row['date']), border=1)
            pdf.cell(50, 8, f"{row['consommation_predite']:,.2f}", border=1, ln=True)
            
        if len(df_predict) > 15:
            pdf.cell(0, 8, f"... et {len(df_predict) - 15} autres jours de previsions.", ln=True)

    pdf.set_y(-20)
    pdf.set_font("Helvetica", "I", 8)
    pdf.set_text_color(150, 150, 150)
    pdf.cell(0, 10, "Rapport genere automatiquement par le Dashboard Energie.", align='C')
    return bytes(pdf.output())

# --- INITIALISATION ---
if 'authenticated' not in st.session_state:
    st.session_state.authenticated = False
    st.session_state.role = None
    st.session_state.username = None
    st.session_state.expires_at = None
    st.session_state['df_pics'] = None
    st.session_state['df_predict'] = None
    st.session_state['df_benchmark'] = None
    st.session_state['best_model_name'] = None
    st.session_state['recommandations_ia'] = None
    st.session_state['run_prediction_next'] = False

# --- PAGE DE CONNEXION ---
if not st.session_state.authenticated:
    st.markdown("<style>[data-testid='stSidebar'], [data-testid='stSidebarCollapsedControl'], [data-testid='collapsedControl'] { display: none; }</style>", unsafe_allow_html=True)
    st.markdown("<div style='height: 7vh'></div>", unsafe_allow_html=True)
    col1, col2, col3 = st.columns([1, 1.25, 1])
    with col2:
        with st.form("login_form"):
            st.markdown(f"""
                <div style="text-align: center; margin-bottom: 8px;">
                    <span class="brand-mark" style="width: 52px; height: 52px; border-radius: 15px; margin-bottom: 16px;">{ICONE_ECLAIR.format(s=26)}</span>
                    <h2 style="margin: 0 0 6px 0; padding: 0; font-size: 1.6rem;">Connexion au système</h2>
                    <p style="color: #5E6E82; margin: 0 0 8px 0; font-size: 0.98rem;">Supervision de la consommation énergétique</p>
                </div>
            """, unsafe_allow_html=True)
            username = st.text_input("Nom d'utilisateur")
            password = st.text_input("Mot de passe", type="password")
            submit = st.form_submit_button("Se connecter", use_container_width=True, type="primary")
            if submit:
                try:
                    response = requests.post("http://localhost:8004/login", json={"username": username, "password": password}, timeout=5)
                    if response.status_code == 200:
                        data = response.json()
                        st.session_state.authenticated = True
                        st.session_state.role = data['role']
                        st.session_state.username = data['username']
                        st.session_state.expires_at = data['expires_at']
                        st.rerun()
                    else:
                        st.error("Identifiants incorrects.")
                except Exception as e:
                    st.error(f"Erreur Auth (8004) : {e}")
    st.stop()

# --- VÉRIFICATION DU MINUTEUR CÔTÉ SERVEUR ---
if st.session_state.expires_at and time.time() > st.session_state.expires_at:
    st.session_state.authenticated = False
    st.session_state.expires_at = None
    st.session_state['session_expired'] = True
    st.rerun()

# --- BARRE LATÉRALE ---
st.sidebar.markdown(f"""
    <div class="side-brand">
        <span class="brand-mark">{ICONE_ECLAIR.format(s=22)}</span>
        <span class="brand-name">Energy Dash</span>
    </div>
""", unsafe_allow_html=True)
_nom_utilisateur = html.escape(str(st.session_state.username))
st.sidebar.markdown(f"""
    <div class="user-card">
        <div class="user-avatar">{_nom_utilisateur[:1].upper()}</div>
        <div>
            <div class="user-label">Connecté</div>
            <div class="user-name">{_nom_utilisateur}</div>
        </div>
    </div>
""", unsafe_allow_html=True)
st.sidebar.markdown(f'<div class="role-badge">Rôle : {html.escape(str(st.session_state.role).upper())}</div>', unsafe_allow_html=True)

# --- MINUTEUR EN TEMPS RÉEL AVEC BARRE DE PROGRESSION ---
if st.session_state.expires_at:
    temps_restant = int(st.session_state.expires_at - time.time())
    if temps_restant > 0:
        expires_at_ms = int(st.session_state.expires_at * 1000)
        total_secondes = 1800
        pourcentage = (temps_restant / total_secondes) * 100
        
        timer_html = f"""
        <style>
            body {{ margin: 0; }}
            .timer-container {{ background: #17283D; border: 1px solid #27394F; border-radius: 10px; padding: 11px 14px; font-family: 'Figtree', sans-serif; font-size: 13px; color: #9FB0C4; }}
            .timer-top {{ display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; }}
            .timer-top b {{ color: #F7BE5B; font-size: 16px; font-weight: 700; font-variant-numeric: tabular-nums; }}
            .progress-bg {{ width: 100%; background: #0F1C2E; border-radius: 5px; height: 6px; overflow: hidden; }}
            .progress-bar {{ background: linear-gradient(90deg, #ef4444, #F5A524); height: 100%; border-radius: 5px; transition: width 1s linear; }}
        </style>
        <div class="timer-container">
            <div class="timer-top">
                <span>Temps restant</span>
                <b><span id="streamlit-timer">...</span></b>
            </div>
            <div class="progress-bg">
                <div id="progress-bar" class="progress-bar" style="width: {pourcentage}%;"></div>
            </div>
        </div>
        <script>
            var countDownDate = {expires_at_ms};
            var totalTime = {total_secondes * 1000};
            
            var x = setInterval(function() {{
                var now = new Date().getTime(); 
                var distance = countDownDate - now;
                
                if (distance < 0) {{
                    clearInterval(x);
                    document.getElementById("streamlit-timer").innerHTML = "EXPIRÉE";
                    document.getElementById("progress-bar").style.width = "0%";
                    window.parent.location.reload();
                }} else {{
                    var m = Math.floor((distance % (1000 * 60 * 60)) / (1000 * 60));
                    var s = Math.floor((distance % (1000 * 60)) / 1000);
                    document.getElementById("streamlit-timer").innerHTML = (m<10?"0"+m:m) + ":" + (s<10?"0"+s:s);
                    
                    var percent = (distance / totalTime) * 100;
                    document.getElementById("progress-bar").style.width = percent + "%";
                }}
            }}, 1000);
        </script>
        """
        with st.sidebar:
            components.html(timer_html, height=65)

st.sidebar.markdown("---")
st.sidebar.subheader("Filtres")

@st.cache_data(ttl=60)
def charger_donnees():
    res = requests.get("http://localhost:8002/raw_data", timeout=30)
    res.raise_for_status()
    return pd.DataFrame(res.json()['data'])

try:
    df_raw = charger_donnees()
    if df_raw.empty:
        st.sidebar.warning("La base est vide.")
        annee_choisie = "Toutes"
    else:
        df_raw['date'] = pd.to_datetime(df_raw['date'])
        df_raw['annee'] = df_raw['date'].dt.year
        annees_dispos = ["Toutes"] + sorted(df_raw['annee'].unique().tolist(), reverse=True)
        annee_choisie = st.sidebar.selectbox("Sélectionner une année", annees_dispos)
except Exception as e:
    st.sidebar.error(f"Erreur Analytics (8002) : {e}")
    annee_choisie = "Toutes"
    df_raw = pd.DataFrame()

if st.sidebar.button("Se déconnecter", use_container_width=True):
    st.session_state.authenticated = False
    st.session_state.expires_at = None
    st.rerun()

# --- ONGLETS ---
if st.session_state.role == "admin":
    tab1, tab2 = st.tabs(["Visualisation", "Administration (Import)"])
    with tab2:
        st.header("Importer un nouveau jeu de données")
        uploaded_file = st.file_uploader("Choisir un fichier CSV", type=["csv"])
        if uploaded_file is not None:
            if st.button("Lancer l'importation", type="primary"):
                files = {"file": (uploaded_file.name, uploaded_file.getvalue(), "text/csv")}
                try:
                    res = requests.post("http://localhost:8001/upload", files=files, timeout=10)
                    st.success(res.json()['message'])
                    st.cache_data.clear()
                    try:
                        requests.post("http://localhost:8002/clear_cache", timeout=5)
                    except:
                        pass
                except Exception as e:
                    st.error(f"Erreur Ingestion (8001) : {e}")
else:
    tab1, = st.tabs(["Visualisation"])

with tab1:
    # --- HERO SECTION ---
    st.markdown(f"""
        <div class="hero-section">
            <svg class="hero-curve" viewBox="0 0 520 160" preserveAspectRatio="none" aria-hidden="true">
                <defs>
                    <linearGradient id="hero-grad" x1="0" x2="1" y1="0" y2="0">
                        <stop offset="0" stop-color="#F5A524" stop-opacity="0"/>
                        <stop offset="0.5" stop-color="#F5A524" stop-opacity="0.55"/>
                        <stop offset="1" stop-color="#F5A524" stop-opacity="0.95"/>
                    </linearGradient>
                    <linearGradient id="hero-fill" x1="0" x2="0" y1="0" y2="1">
                        <stop offset="0" stop-color="#F5A524" stop-opacity="0.16"/>
                        <stop offset="1" stop-color="#F5A524" stop-opacity="0"/>
                    </linearGradient>
                </defs>
                <path d="M0 112 C40 108 62 96 96 92 S150 46 184 50 S236 100 270 94 S322 58 356 38 S414 78 448 64 S498 40 520 32 L520 160 L0 160 Z" fill="url(#hero-fill)"/>
                <path d="M0 112 C40 108 62 96 96 92 S150 46 184 50 S236 100 270 94 S322 58 356 38 S414 78 448 64 S498 40 520 32" fill="none" stroke="url(#hero-grad)" stroke-width="2.5" stroke-linecap="round" vector-effect="non-scaling-stroke"/>
            </svg>
            <div class="hero-body">
                <h1 class="hero-title"><span class="bolt">{ICONE_ECLAIR.format(s=36)}</span>Energy Dashboard</h1>
                <p class="hero-subtitle">Supervision et Prédiction de la consommation - <b>{annee_choisie}</b></p>
            </div>
        </div>
    """, unsafe_allow_html=True)

    if st.button("Actualiser les données"):
        st.cache_data.clear()
        st.rerun()

    if not df_raw.empty:
        df_filtre = df_raw[df_raw['annee'] == annee_choisie] if annee_choisie != "Toutes" else df_raw
        total_conso = df_filtre['consommation'].sum()
        moyenne_conso = df_filtre['consommation'].mean()
        
        # --- CARTES KPI ---
        st.markdown(f"""
            <div class="kpi-container">
                <div class="kpi-card">
                    <div class="kpi-title"><span class="kpi-dot"></span>Consommation totale</div>
                    <div class="kpi-value"><span class="kpi-num">{total_conso:,.0f}</span> <span class="kpi-unit">kWh</span></div>
                </div>
                <div class="kpi-card">
                    <div class="kpi-title"><span class="kpi-dot" style="background: #2563C9;"></span>Consommation moyenne</div>
                    <div class="kpi-value"><span class="kpi-num">{moyenne_conso:,.2f}</span> <span class="kpi-unit">kWh</span></div>
                </div>
                <div class="kpi-card">
                    <div class="kpi-title"><span class="kpi-dot" style="background: #0E8A7D;"></span>Zones suivies</div>
                    <div class="kpi-value">{df_filtre['zone'].nunique()}</div>
                </div>
                <div class="kpi-card">
                    <div class="kpi-title"><span class="kpi-dot" style="background: #8E7DBE;"></span>Période couverte</div>
                    <div class="kpi-value kpi-small">{df_filtre['date'].min().strftime('%d/%m/%Y')} au {df_filtre['date'].max().strftime('%d/%m/%Y')}</div>
                </div>
            </div>
        """, unsafe_allow_html=True)

        # --- GRAPHIQUES ---
        col3, col4 = st.columns(2)
        with col3:
            conso_zone = df_filtre.groupby('zone')['consommation'].sum().reset_index()
            fig_zone = px.pie(conso_zone, names='zone', values='consommation', title="Consommation par Zone", color_discrete_sequence=COULEURS_ZONES)
            fig_zone.update_traces(hole=0.58, textinfo='percent', textfont=dict(size=11, color='#ffffff'),
                                   marker=dict(line=dict(color='#ffffff', width=2)))
            style_fig(fig_zone)
            fig_zone.update_layout(
                height=360,
                legend=dict(orientation="v", xref="container", x=0.98, xanchor="right", yanchor="middle", y=0.5, title_text="Zone")
            )
            st.plotly_chart(fig_zone, use_container_width=True, theme=None)
        with col4:
            conso_type = df_filtre.groupby('type_energie')['consommation'].sum().reset_index()
            fig_type = px.bar(conso_type, x='type_energie', y='consommation', title="Consommation par Type",
                              color='type_energie', color_discrete_map=COULEURS_TYPE)
            style_fig(fig_type)
            fig_type.update_traces(marker_line_width=0)
            fig_type.update_layout(
                height=360, showlegend=False, bargap=0.5,
                yaxis_tickformat="~s"
            )
            fig_type.update_yaxes(title_text="kWh")
            st.plotly_chart(fig_type, use_container_width=True, theme=None)

        df_courbe = df_filtre.groupby('date')['consommation'].sum().reset_index()
        fig_line = px.line(df_courbe, x='date', y='consommation', title="Évolution de la consommation", color_discrete_sequence=['#2563C9'])
        style_fig(fig_line)
        fig_line.update_traces(line=dict(width=2), fill='tozeroy', fillcolor='rgba(37, 99, 201, 0.08)')
        fig_line.update_layout(
            height=380, hovermode="x unified",
            yaxis_tickformat="~s"
        )
        fig_line.update_yaxes(title_text="kWh")
        st.plotly_chart(fig_line, use_container_width=True, theme=None)

    # --- SECTION IA ET PRÉDICTION ---
    st.markdown("<div style='height: 14px'></div>", unsafe_allow_html=True)
    st.subheader("Analyse complète (Détection IA + Prédiction 1 mois)")
    
    if st.button("Lancer l'analyse complète", use_container_width=True, type="primary"):
        with st.spinner("1/2 - Détection des pics..."):
            try:
                url_detect = f"http://localhost:8003/detect?annee={annee_choisie}" if annee_choisie != "Toutes" else "http://localhost:8003/detect"
                res_detect = requests.post(url_detect, timeout=15)
                
                if res_detect.status_code != 200:
                    st.error(f"Erreur serveur IA ({res_detect.status_code}) : {res_detect.text}")
                else:
                    data = res_detect.json()
                    st.session_state['ia_message'] = data.get('message', 'Analyse terminée.')
                    if 'pics' in data and len(data['pics']) > 0:
                        df_temp = pd.DataFrame(data['pics'])
                        df_temp['date'] = pd.to_datetime(df_temp['date'])
                        df_temp = df_temp.sort_values(by='date')
                        df_temp['date'] = df_temp['date'].dt.strftime('%Y-%m-%d')
                        st.session_state['df_pics'] = df_temp
                    else:
                        st.session_state['df_pics'] = None
                    
                    st.session_state['run_prediction_next'] = True
                    st.rerun()
            except Exception as e:
                st.error(f"Erreur de communication avec l'IA : {e}")

    if st.session_state.get('run_prediction_next'):
        st.session_state['run_prediction_next'] = False
        with st.spinner("2/2 - Benchmark et Prédiction des 30 prochains jours..."):
            try:
                url_pred = f"http://localhost:8005/predict?annee={annee_choisie}" if annee_choisie != "Toutes" else "http://localhost:8005/predict"
                res_pred = requests.post(url_pred, timeout=15)
                
                if res_pred.status_code != 200:
                    st.error(f"Erreur serveur Prédiction ({res_pred.status_code}) : {res_pred.text}")
                else:
                    data = res_pred.json()
                    st.session_state['pred_message'] = data.get('message', 'Prédiction terminée.')
                    st.session_state['df_benchmark'] = pd.DataFrame(data.get('benchmark', []))
                    st.session_state['best_model_name'] = data.get('best_model', 'Inconnu')
                    
                    if 'predictions' in data and len(data['predictions']) > 0:
                        st.session_state['df_predict'] = pd.DataFrame(data['predictions'])
                    else:
                        st.session_state['df_predict'] = None
                    st.rerun()
            except Exception as e:
                st.error(f"Erreur de communication avec la Prédiction : {e}")

    # --- AFFICHAGE BENCHMARK ---
    if st.session_state.get('df_benchmark') is not None:
        st.markdown("### Benchmark des Modèles de Prédiction")
        st.info(f"Le modèle le plus performant est : **{st.session_state['best_model_name']}**")
        
        df_bench_display = st.session_state['df_benchmark'].copy()
        df_bench_display = df_bench_display.rename(columns={
            "MAE": "MAE (Mean Absolute Error)",
            "RMSE": "RMSE (Root Mean Squared Error)",
            "R2": "R² (Coefficient de Détermination)"
        })
        
        st.dataframe(
            df_bench_display.style.highlight_max(subset=['R² (Coefficient de Détermination)'], color='#CDEFD9')
                                   .highlight_min(subset=['MAE (Mean Absolute Error)', 'RMSE (Root Mean Squared Error)'], color='#CDEFD9'),
            use_container_width=True
        )

    # --- AFFICHAGE IA ET RECOMMANDATIONS ---
    if st.session_state.get('ia_message'):
        st.success(st.session_state['ia_message'])
        
    if st.session_state.get('df_pics') is not None:
        df_pics = st.session_state['df_pics']
        
        recommandations = generer_recommandations(df_pics, df_raw)
        st.session_state['recommandations_ia'] = recommandations
        st.markdown(f"<div class='reco-card'>\n\n{recommandations}\n\n</div>", unsafe_allow_html=True)
        
        if not df_raw.empty:
            df_filtre_ia = df_raw[df_raw['annee'] == annee_choisie] if annee_choisie != "Toutes" else df_raw
            st.info(f"💡 **Moyenne pour l'analyse :** {df_filtre_ia['consommation'].mean():,.2f} kWh")
        
        if not df_pics.empty:
            st.dataframe(df_pics, use_container_width=True, column_config={
                "date": "Date", "zone": "Zone",
                "consommation": st.column_config.NumberColumn("Conso (kWh)", format="%.2f"),
                "score_anomalie": st.column_config.NumberColumn("Score IA", format="%.3f"),
                "Severite": "Niveau", "Explication": "Analyse de l'IA"
            })
            csv_filename = "pics_detectes.csv"
            df_pics.to_csv(csv_filename, index=False, encoding='utf-8-sig', sep=';')
            with open(csv_filename, "rb") as f:
                st.download_button("Télécharger les pics (CSV)", data=f, file_name=csv_filename, mime='text/csv')

    # --- AFFICHAGE PRÉDICTION ---
    if st.session_state.get('pred_message'):
        st.success(st.session_state['pred_message'])
        
    if st.session_state.get('df_predict') is not None:
        df_predict = st.session_state['df_predict']
        
        st.dataframe(df_predict, use_container_width=True, column_config={
            "date": "Date Future",
            "consommation_predite": st.column_config.NumberColumn("Consommation Prédite (kWh)", format="%.2f")
        })
        
        # --- NOUVEAU : BOUTON D'EXPORT EXCEL (CSV) POUR LES PRÉDICTIONS ---
        csv_pred_filename = "predictions_30_jours.csv"
        df_predict.to_csv(csv_pred_filename, index=False, encoding='utf-8-sig', sep=';')
        with open(csv_pred_filename, "rb") as f:
            st.download_button(
                label="📥 Télécharger les prédictions (CSV)",
                data=f,
                file_name=csv_pred_filename,
                mime='text/csv'
            )
        # -----------------------------------------------------------------

        if not df_raw.empty:
            df_hist = df_raw[df_raw['annee'] == annee_choisie] if annee_choisie != "Toutes" else df_raw
            df_hist_group = df_hist.groupby('date')['consommation'].sum().reset_index()
            
            if annee_choisie == "Toutes":
                derniere_date = df_hist_group['date'].max()
                date_limite = derniere_date - pd.Timedelta(days=180)
                df_hist_group = df_hist_group[df_hist_group['date'] >= date_limite]
                titre_graph = "Historique (6 derniers mois) vs Prédiction (30 jours)"
            else:
                titre_graph = "Historique vs Prédiction (30 jours)"
            
            fig_pred = px.line()
            fig_pred.add_scatter(x=df_hist_group['date'], y=df_hist_group['consommation'], mode='lines', name='Historique', line=dict(color='#2563C9', width=2))
            fig_pred.add_scatter(x=pd.to_datetime(df_predict['date']), y=df_predict['consommation_predite'], mode='lines+markers', name='Prédiction', line=dict(color='#F5A524', width=2.5, dash='dash'), marker=dict(size=5))
            
            style_fig(fig_pred)
            fig_pred.update_layout(
                title=dict(text=titre_graph),
                yaxis_tickformat="~s",
                hovermode="x unified", height=400,
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
            )
            fig_pred.update_xaxes(title_text="Date")
            fig_pred.update_yaxes(title_text="Consommation (kWh)")
            st.plotly_chart(fig_pred, use_container_width=True, theme=None)

    # --- GÉNÉRATION DU RAPPORT PDF ---
    st.markdown("---")
    st.subheader("Génération de Rapport")
    
    with st.form("form_rapport"):
        st.write("Génère le rapport PDF complet (Graphiques, Benchmark, Recommandations IA, Prédictions).")
        submit_rapport = st.form_submit_button("Préparer le Rapport d'Analyse (PDF)", use_container_width=True, type="primary")
        
        if submit_rapport:
            with st.spinner("Génération du PDF..."):
                try:
                    df_filtre_rapport = df_raw[df_raw['annee'] == annee_choisie] if annee_choisie != "Toutes" else df_raw
                    label_rapport = f"Année {annee_choisie}" if annee_choisie != "Toutes" else "Toutes les données"
                    
                    total_rapport = df_filtre_rapport['consommation'].sum()
                    moyenne_rapport = df_filtre_rapport['consommation'].mean()
                    
                    pics_rapport = st.session_state.get('df_pics', None)
                    if pics_rapport is not None and annee_choisie != "Toutes":
                        pics_rapport = pics_rapport[pics_rapport['date'].str.startswith(str(annee_choisie))]
                    
                    predict_rapport = st.session_state.get('df_predict', None)
                    bench_rapport = st.session_state.get('df_benchmark', None)
                    best_model = st.session_state.get('best_model_name', None)
                    reco_rapport = st.session_state.get('recommandations_ia', None)
                    
                    pdf_bytes = generer_rapport_pdf(
                        annee_label=label_rapport,
                        total_conso=total_rapport,
                        moyenne_conso=moyenne_rapport,
                        df_filtre=df_filtre_rapport,
                        df_pics=pics_rapport,
                        df_predict=predict_rapport,
                        df_benchmark=bench_rapport,
                        best_model_name=best_model,
                        recommandations_ia=reco_rapport
                    )
                    st.session_state['pdf_rapport'] = pdf_bytes
                    st.session_state['pdf_nom'] = f"Rapport_Energie_{annee_choisie}.pdf"
                except Exception as e:
                    st.error(f"Erreur PDF : {e}")

    if st.session_state.get('pdf_rapport') is not None:
        st.success("Le rapport est prêt !")
        st.download_button("Cliquez ici pour télécharger le PDF", data=st.session_state['pdf_rapport'], file_name=st.session_state['pdf_nom'], mime="application/pdf", use_container_width=True)