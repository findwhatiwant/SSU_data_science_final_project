# KBO 용병 방출 분석 — 시각화 웹 (Toss 스타일)

`kbo_foreign_efficiency_v4_improved.ipynb` 가 만든 결과 CSV(`data/v4_results/*.csv`)를
인터랙티브 그래프로 보는 Streamlit 대시보드. (matplotlib 대신 **Plotly** 사용)

## 실행

```bash
pip install -r webapp/requirements.txt
streamlit run webapp/app.py
```

브라우저에서 `http://localhost:8501` 이 열린다.

## 특징

- **분석 5종**: 8-B(성적 vs 연봉 vs 가성비), 8-C(종합 가성비), 변수 중요도, A/B 비교, 절제실험
- 각 화면에서 **그래프 종류(막대 / 가로막대 / 도넛 / 선)** 와 **선수 유형**을 직접 고름
- 8-B·8-C는 `단독 예측력(AUC)` / `기여도(gain 비중)` 토글, **결론 배지** 자동 표시
- 원본 수치 표 보기 + CSV 다운로드

## 데이터

- `data/v4_results/` 에 CSV가 있으면 그걸 읽는다.
- 없으면 **데모 데이터**로 디자인을 미리 보여주고, 상단에 안내 배너가 뜬다.
  노트북의 `10. 결과 수치 CSV 출력` 셀을 실행하면 실제 결과로 자동 전환된다.
