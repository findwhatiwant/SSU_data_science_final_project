# -*- coding: utf-8 -*-
"""
KBO 외국인 용병 방출 분석 — 결과 시각화 대시보드 (Toss 스타일)

실행:  streamlit run webapp/app.py
의존성: streamlit, plotly, pandas, numpy  (matplotlib 안 씀 — Plotly로 인터랙티브 시각화)

data/v4_results/*.csv 가 있으면 그걸 읽고, 없으면 데모 데이터로 디자인을 미리 보여준다.
"""
from pathlib import Path
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

# ──────────────────────────────────────────────────────────────────────────
# 0. 경로 / 기본 설정
# ──────────────────────────────────────────────────────────────────────────
ROOT = Path(__file__).resolve().parent.parent
RESULT_DIR = ROOT / "data" / "v4_results"

st.set_page_config(page_title="KBO 용병 방출 분석", page_icon="⚾", layout="wide")

# 토스 팔레트
TOSS_BLUE = "#3182F6"
TOSS_INK = "#191F28"
TOSS_GREY = "#8B95A1"
TOSS_BG = "#F2F4F6"
PALETTE = ["#3182F6", "#FFB020", "#00C896", "#F04452", "#8B5CF6", "#15C2C2"]

# ──────────────────────────────────────────────────────────────────────────
# 1. 토스풍 글로벌 스타일 (Pretendard 폰트 + 카드 + 둥근 모서리)
# ──────────────────────────────────────────────────────────────────────────
st.markdown(
    """
    <style>
    @import url('https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/static/pretendard.css');
    html, body, [class*="css"], .stMarkdown, .stSelectbox, .stRadio, button {
        font-family: 'Pretendard', -apple-system, BlinkMacSystemFont, sans-serif !important;
    }
    .stApp { background: #F2F4F6; }
    .block-container { padding-top: 2.2rem; padding-bottom: 3rem; max-width: 1100px; }
    /* 헤더 */
    .hero-title { font-size: 30px; font-weight: 800; color: #191F28; letter-spacing: -0.5px; margin-bottom: 4px; }
    .hero-sub   { font-size: 15px; color: #8B95A1; margin-bottom: 6px; }
    /* 카드 */
    .toss-card {
        background: #FFFFFF; border-radius: 24px; padding: 26px 28px;
        box-shadow: 0 1px 2px rgba(0,0,0,0.04), 0 8px 24px rgba(0,0,0,0.04);
        margin-bottom: 18px;
    }
    .card-title { font-size: 19px; font-weight: 700; color: #191F28; margin-bottom: 2px; }
    .card-desc  { font-size: 13.5px; color: #8B95A1; margin-bottom: 6px; line-height: 1.5; }
    /* 결론 배지 */
    .verdict {
        display: inline-block; background: #EAF2FE; color: #3182F6;
        font-weight: 700; font-size: 14px; border-radius: 12px; padding: 9px 14px; margin-top: 4px;
    }
    /* 데모 안내 배너 */
    .demo-banner {
        background: #FFF7E6; border: 1px solid #FFE2A8; color: #B8860B;
        border-radius: 16px; padding: 14px 18px; font-size: 14px; margin-bottom: 16px;
    }
    /* KPI */
    .kpi-num { font-size: 26px; font-weight: 800; color: #3182F6; }
    .kpi-lab { font-size: 13px; color: #8B95A1; }
    /* 라디오/셀렉트 라벨 */
    label, .stRadio label { color: #4E5968 !important; font-weight: 600; }
    section[data-testid="stSidebar"] { background: #FFFFFF; }
    /* 표 */
    .stDataFrame { border-radius: 16px; overflow: hidden; }
    </style>
    """,
    unsafe_allow_html=True,
)


# ──────────────────────────────────────────────────────────────────────────
# 2. 데이터 로드 (없으면 데모 생성)
# ──────────────────────────────────────────────────────────────────────────
FILES = {
    "ab": "v4_ab_compare.csv",
    "ablation": "v4_ablation.csv",
    "importance": "v4_importance.csv",
    "pvs_auc": "v4_perf_vs_salary_auc.csv",
    "pvs_gain": "v4_perf_vs_salary_gain.csv",
    "pvc_auc": "v4_value_composite_auc.csv",
    "pvc_gain": "v4_value_composite_gain.csv",
}


def _demo():
    """CSV가 없을 때 디자인 미리보기용 그럴듯한 더미 데이터."""
    rng = np.random.default_rng(42)
    d = {}
    d["ab"] = pd.DataFrame({
        "player_type": ["pitcher", "pitcher", "hitter", "hitter"],
        "version": ["v3_재현", "v4_개선", "v3_재현", "v4_개선"],
        "n": [99, 190, 53, 88], "feats": [8, 12, 8, 12],
        "AUC": [0.701, 0.768, 0.689, 0.742], "std": [0.06, 0.05, 0.07, 0.06],
        "baseline": [0.5, 0.5, 0.5, 0.5]})
    abl_rows = []
    for pt in ["pitcher", "hitter"]:
        for s, a in [("v3(기준)", 0.70), ("+개선1(데이터보존)", 0.75),
                     ("+개선2(피처추가)", 0.72), ("v4(1+2 결합)", 0.77)]:
            abl_rows.append({"player_type": pt, "설정": s, "n": 150, "feats": 10,
                             "AUC": round(a + rng.normal(0, 0.01), 3), "std": 0.05})
    d["ablation"] = pd.DataFrame(abl_rows)
    feats_p = ["salary", "tenure", "WHIP", "year", "G", "ERA", "SO", "WPCT", "salary_missing"]
    imp_rows = []
    for pt, feats in [("pitcher", feats_p), ("hitter", ["salary", "OPS", "tenure", "G", "year", "HR", "AVG"])]:
        vals = sorted(rng.uniform(1, 12, len(feats)), reverse=True)
        for f, v in zip(feats, vals):
            imp_rows.append({"player_type": pt, "feature": f, "gain": round(v, 2)})
    d["importance"] = pd.DataFrame(imp_rows)
    for key, cats in [("pvs", ["성적만", "연봉(절대액)만", "가성비만", "전체"]),
                      ("pvc", ["성적종합만", "연봉(절대액)만", "가성비2만", "전체"])]:
        rows = []
        for pt in ["pitcher", "hitter"]:
            base = [0.70, 0.62, 0.66, 0.77]
            for s, a in zip(cats, base):
                rows.append({"player_type": pt, "설정": s, "n": 150, "feats": 7,
                             "AUC": round(a + rng.normal(0, 0.01), 3), "std": 0.05})
        d[f"{key}_auc"] = pd.DataFrame(rows)
        gcats = (["성적(7개 합)", "연봉(절대액)", "가성비(WPCT/연봉)"] if key == "pvs"
                 else ["성적종합점수", "연봉(절대액)", "가성비2(종합/연봉)"])
        grows = []
        for pt in ["pitcher", "hitter"]:
            g = rng.uniform(20, 120, 3)
            for name, gv in zip(gcats, g):
                grows.append({"player_type": pt, "요인": name,
                              "gain합계": round(gv, 1), "비중(%)": round(gv / g.sum() * 100, 1)})
        d[f"{key}_gain"] = pd.DataFrame(grows)
    return d


@st.cache_data(show_spinner=False)
def load_data():
    have = RESULT_DIR.exists() and any((RESULT_DIR / f).exists() for f in FILES.values())
    if not have:
        return _demo(), False
    data = {}
    for key, fname in FILES.items():
        p = RESULT_DIR / fname
        data[key] = pd.read_csv(p) if p.exists() else None
    return data, True


DATA, IS_REAL = load_data()


# ──────────────────────────────────────────────────────────────────────────
# 3. 공통 차트 헬퍼 (Plotly · 토스 톤)
# ──────────────────────────────────────────────────────────────────────────
def _base_layout(fig, height=420):
    fig.update_layout(
        height=height, margin=dict(l=10, r=10, t=20, b=10),
        font=dict(family="Pretendard", color=TOSS_INK, size=13),
        plot_bgcolor="white", paper_bgcolor="white",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, font=dict(color=TOSS_GREY)),
    )
    fig.update_xaxes(showgrid=False, zeroline=False, linecolor="#E5E8EB")
    fig.update_yaxes(showgrid=True, gridcolor="#F2F4F6", zeroline=False)
    return fig


def bar_grouped(df, cat, value, err=None, horizontal=False, ylim=None):
    fig = go.Figure()
    groups = df["player_type"].unique()
    for i, pt in enumerate(groups):
        sub = df[df["player_type"] == pt]
        eb = dict(type="data", array=sub[err], visible=True, color="#C7CDD4") if err else None
        if horizontal:
            fig.add_bar(y=sub[cat], x=sub[value], name=pt, orientation="h",
                        marker_color=PALETTE[i % len(PALETTE)], error_x=eb,
                        text=sub[value].round(3), textposition="outside")
        else:
            fig.add_bar(x=sub[cat], y=sub[value], name=pt,
                        marker_color=PALETTE[i % len(PALETTE)], error_y=eb,
                        text=sub[value].round(3), textposition="outside")
    fig.update_traces(marker_line_width=0, textfont=dict(color=TOSS_INK, size=12))
    if ylim and not horizontal:
        fig.update_yaxes(range=ylim)
    if ylim and horizontal:
        fig.update_xaxes(range=ylim)
    fig.update_layout(barmode="group", bargap=0.25, bargroupgap=0.08)
    return _base_layout(fig)


def donut(df, cat, value):
    fig = go.Figure(go.Pie(
        labels=df[cat], values=df[value], hole=0.62,
        marker=dict(colors=PALETTE), sort=False,
        textinfo="label+percent", textfont=dict(size=13, color=TOSS_INK),
        insidetextorientation="horizontal"))
    fig.update_traces(marker_line=dict(color="white", width=3))
    return _base_layout(fig, height=420)


def line_chart(df, cat, value):
    fig = go.Figure()
    for i, pt in enumerate(df["player_type"].unique()):
        sub = df[df["player_type"] == pt]
        fig.add_trace(go.Scatter(
            x=sub[cat], y=sub[value], name=pt, mode="lines+markers",
            line=dict(color=PALETTE[i % len(PALETTE)], width=3, shape="spline"),
            marker=dict(size=9)))
    return _base_layout(fig)


def card_open(title, desc=""):
    st.markdown(f"<div class='toss-card'><div class='card-title'>{title}</div>"
                f"<div class='card-desc'>{desc}</div>", unsafe_allow_html=True)


def card_close():
    st.markdown("</div>", unsafe_allow_html=True)


# ──────────────────────────────────────────────────────────────────────────
# 4. 헤더
# ──────────────────────────────────────────────────────────────────────────
st.markdown("<div class='hero-title'>⚾ KBO 외국인 용병 방출 분석</div>", unsafe_allow_html=True)
st.markdown("<div class='hero-sub'>v4 모델 결과 CSV를 원하는 그래프로 살펴보세요</div>", unsafe_allow_html=True)

if not IS_REAL:
    st.markdown(
        "<div class='demo-banner'>📂 <b>데모 데이터</b>로 보고 있어요. "
        "노트북의 <code>10. 결과 수치 CSV 출력</code> 셀을 실행해 "
        "<code>data/v4_results/</code> 에 CSV가 생기면 실제 결과로 자동 전환됩니다.</div>",
        unsafe_allow_html=True)


# ──────────────────────────────────────────────────────────────────────────
# 5. 분석 선택
# ──────────────────────────────────────────────────────────────────────────
VIEW = st.radio(
    "분석 선택",
    ["성적 vs 연봉 vs 가성비 (8-B)",
     "종합 가성비 (8-C)",
     "변수 중요도",
     "A/B 비교 (v3 → v4)",
     "절제실험 (개선1 vs 2)"],
    horizontal=True,
)

c1, c2 = st.columns([1, 1])
with c1:
    PT = st.selectbox("선수 유형", ["둘 다", "투수(pitcher)", "타자(hitter)"])
pt_filter = {"투수(pitcher)": ["pitcher"], "타자(hitter)": ["hitter"], "둘 다": ["pitcher", "hitter"]}[PT]


def filt(df):
    return df[df["player_type"].isin(pt_filter)].copy()


# ──────────────────────────────────────────────────────────────────────────
# 6. 뷰별 렌더링
# ──────────────────────────────────────────────────────────────────────────
def render_perf_vs(prefix, title_kr, gain_cats_note):
    """8-B / 8-C 공통: 예측력(AUC) 또는 기여도(gain) 토글."""
    with c2:
        metric = st.selectbox("볼 지표", ["단독 예측력 (AUC)", "기여도 (gain 비중)"], key=prefix)
    if metric.startswith("단독"):
        df = filt(DATA[f"{prefix}_auc"])
        chart = st.radio("그래프 종류", ["막대그래프", "가로 막대", "선그래프"],
                         horizontal=True, key=f"{prefix}_c")
        card_open(f"{title_kr} · 단독 예측력",
                  "각 요인만으로 방출을 얼마나 맞추나 (ROC-AUC, 0.5=무작위). 값이 높을수록 영향력 큼.")
        if chart == "막대그래프":
            fig = bar_grouped(df, "설정", "AUC", err="std", ylim=[0.4, 0.9])
        elif chart == "가로 막대":
            fig = bar_grouped(df, "설정", "AUC", err="std", horizontal=True, ylim=[0.4, 0.9])
        else:
            fig = line_chart(df, "설정", "AUC")
        st.plotly_chart(fig, use_container_width=True)
        # 결론 배지 (전체 제외 단독 1위)
        for pt in pt_filter:
            s = df[(df["player_type"] == pt) & (df["설정"] != "전체")]
            if len(s):
                top = s.loc[s["AUC"].idxmax()]
                st.markdown(f"<span class='verdict'>{pt} · 단독 예측력 1위 → "
                            f"{top['설정']} (AUC {top['AUC']:.3f})</span>", unsafe_allow_html=True)
        card_close()
    else:
        df = filt(DATA[f"{prefix}_gain"])
        chart = st.radio("그래프 종류", ["도넛", "막대그래프"], horizontal=True, key=f"{prefix}_g")
        card_open(f"{title_kr} · 기여도(gain) 비중", gain_cats_note)
        if chart == "도넛":
            cols = st.columns(len(pt_filter))
            for col, pt in zip(cols, pt_filter):
                with col:
                    st.markdown(f"<div class='card-desc'>{pt}</div>", unsafe_allow_html=True)
                    st.plotly_chart(donut(df[df["player_type"] == pt], "요인", "gain합계"),
                                    use_container_width=True)
        else:
            st.plotly_chart(bar_grouped(df, "요인", "비중(%)"), use_container_width=True)
        for pt in pt_filter:
            s = df[df["player_type"] == pt]
            if len(s):
                top = s.loc[s["비중(%)"].idxmax()]
                st.markdown(f"<span class='verdict'>{pt} · gain 비중 1위 → "
                            f"{top['요인']} ({top['비중(%)']:.1f}%)</span>", unsafe_allow_html=True)
        card_close()
    return df


if VIEW.startswith("성적 vs 연봉"):
    df_show = render_perf_vs(
        "pvs", "성적 vs 연봉 vs 가성비",
        "가성비 = 핵심지표(투수 WPCT, 타자 OPS) / 연봉. 모델이 방출을 가를 때 각 요인을 얼마나 썼나.")

elif VIEW.startswith("종합 가성비"):
    df_show = render_perf_vs(
        "pvc", "성적종합 vs 연봉 vs 가성비2",
        "가성비2 = 성적 7개 z-score 평균 / 연봉. 종합 가성비로 바꿔도 결론이 유지되는지 확인.")

elif VIEW.startswith("변수 중요도"):
    df = filt(DATA["importance"]).sort_values("gain")
    with c2:
        topn = st.slider("상위 N개", 3, 12, 8)
    chart = st.radio("그래프 종류", ["가로 막대", "막대그래프"], horizontal=True)
    card_open("v4 변수 중요도 (gain)", "전체 모델이 방출 예측에 각 변수를 얼마나 활용했나. 위에 있을수록 중요.")
    df = pd.concat([x.nlargest(topn, "gain") for _, x in df.groupby("player_type")])
    if chart == "가로 막대":
        st.plotly_chart(bar_grouped(df.sort_values("gain"), "feature", "gain", horizontal=True),
                        use_container_width=True)
    else:
        st.plotly_chart(bar_grouped(df, "feature", "gain"), use_container_width=True)
    card_close()
    df_show = df

elif VIEW.startswith("A/B"):
    df = filt(DATA["ab"])
    chart = st.radio("그래프 종류", ["막대그래프", "가로 막대", "선그래프"], horizontal=True)
    card_open("A/B 비교 · v3 재현 → v4 개선",
              "데이터 보존 + 피처 추가로 예측력이 얼마나 올랐나 (ROC-AUC).")
    if chart == "막대그래프":
        fig = bar_grouped(df, "version", "AUC", err="std", ylim=[0.4, 0.9])
    elif chart == "가로 막대":
        fig = bar_grouped(df, "version", "AUC", err="std", horizontal=True, ylim=[0.4, 0.9])
    else:
        fig = line_chart(df, "version", "AUC")
    st.plotly_chart(fig, use_container_width=True)
    # 향상폭 KPI
    kc = st.columns(len(pt_filter))
    for col, pt in zip(kc, pt_filter):
        s = df[df["player_type"] == pt].set_index("version")["AUC"]
        if {"v3_재현", "v4_개선"}.issubset(s.index):
            gain = s["v4_개선"] - s["v3_재현"]
            with col:
                st.markdown(f"<div class='kpi-num'>{gain:+.3f}</div>"
                            f"<div class='kpi-lab'>{pt} AUC 향상폭</div>", unsafe_allow_html=True)
    card_close()
    df_show = df

else:  # 절제실험
    df = filt(DATA["ablation"])
    chart = st.radio("그래프 종류", ["막대그래프", "가로 막대", "선그래프"], horizontal=True)
    card_open("절제실험 · 개선1(데이터보존) vs 개선2(피처추가)",
              "어떤 개선이 예측력에 더 기여했는지 단독 효과를 비교.")
    if chart == "막대그래프":
        fig = bar_grouped(df, "설정", "AUC", err="std", ylim=[0.4, 0.9])
    elif chart == "가로 막대":
        fig = bar_grouped(df, "설정", "AUC", err="std", horizontal=True, ylim=[0.4, 0.9])
    else:
        fig = line_chart(df, "설정", "AUC")
    st.plotly_chart(fig, use_container_width=True)
    card_close()
    df_show = df


# ──────────────────────────────────────────────────────────────────────────
# 7. 원본 데이터 보기 + 다운로드
# ──────────────────────────────────────────────────────────────────────────
with st.expander("📋 이 그래프의 원본 수치 보기"):
    st.dataframe(df_show.reset_index(drop=True), use_container_width=True)
    st.download_button("이 표 CSV로 받기",
                       df_show.to_csv(index=False).encode("utf-8-sig"),
                       file_name="view_data.csv", mime="text/csv")
