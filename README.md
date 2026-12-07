# 총이 많으면 더 위험할까? 데이터로 본 세계 총기 폭력

> 🚧 작업 중인 프로젝트입니다. 분석이 끝나면 핵심 발견과 대표 차트를 이 자리에 정리합니다.

## 핵심 발견
_(분석 완료 후 작성: 숫자를 포함한 3줄 요약)_

## 질문
국가 간 총기 살인율 차이는 **총기 보유량**으로 설명되는가, 아니면 **불평등·소득 같은 사회경제 요인**으로 설명되는가?

## 데이터
| 파일 | 내용 | 단위 | 기간 |
|---|---|---|---|
| `civilian_firearms_2017.csv` | 민간 총기 보유량 (100명당, 등록/미등록) | 국가·지역 | 2017 |
| `country_gun_profile.csv` | 국가별 총기·살인·사회경제 지표 요약 | 국가 (217) | 요약 |
| `firearm_homicides_country_year.csv` | 살인율, 총기 살인율, 사회경제 변수 패널 | 국가 × 연도 (187개국) | 2000–2024 |
| `homicide_long_run_western_europe.csv` | 서유럽 장기 살인율 | 국가 × 연도 | 1250–2023 |

컬럼별 정의와 결측률은 [`reports/data_dictionary.csv`](reports/data_dictionary.csv)에 정리했습니다.

## 데이터 품질에서 발견한 것 ([01_data_audit](notebooks/01_data_audit.ipynb))
- 총기 살인 데이터는 사하라 이남 아프리카 48개국 중 5개국, 저소득국 25개국 중 1개국에만 있습니다. 따라서 결론은 **아메리카·유럽, 중·고소득국 중심**입니다.
- 총기 살인율은 2005년부터 보고되며 2023년 이후는 보고 지연으로 커버리지가 급감합니다.
- 파나마 2006–2011년은 총기 살인이 전체 살인보다 많은 불가능한 값이라 제외했습니다.

![지역별 데이터 커버리지](reports/figures/01_coverage_by_region.png)

## 분석 과정
| 노트북 | 내용 | 상태 |
|---|---|---|
| [01_data_audit](notebooks/01_data_audit.ipynb) | 데이터 사전, 결측 패턴, 논리 점검, 정제 규칙 도출 | ✅ |
| 02_cleaning | 정제 규칙 적용, 분석용 테이블 생성 | ⬜ |
| 03_eda | 탐색적 분석 | ⬜ |
| 04_modeling | 회귀분석과 견고성 점검 | ⬜ |
| 05_long_run_europe | 서유럽 700년 살인율 추세 | ⬜ |

## 한계
_(분석 완료 후 작성)_

## 재현 방법
```bash
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
jupyter notebook notebooks/
```

## 폴더 구조
```
data/raw/          원본 데이터 (수정하지 않음)
data/processed/    정제된 분석용 데이터
notebooks/         분석 노트북 (번호 순서대로 실행)
src/               공통 함수 (데이터 로딩, 차트 스타일)
reports/figures/   차트 이미지
app/               (예정) 인터랙티브 대시보드
```

## 데이터 출처
_(확인 필요: 원 다운로드 페이지와 라이선스를 적을 것)_ 컬럼 구성으로 보아 다음 기관의 자료를 가공한 것으로 추정됩니다.
- Small Arms Survey: 민간 총기 보유량 (2017)
- UNODC: 살인 통계
- World Bank: 사회경제 지표, 지역·소득 분류
- Our World in Data: 서유럽 장기 살인율
