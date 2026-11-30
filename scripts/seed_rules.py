"""Seed supported validation rules and retire legacy benchmark validations."""
import json
import sys
import os
from sqlalchemy import case, func, or_, tuple_
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.database import SessionLocal, init_db
from app.models import AppConfig, QualityScore, Rule, ValidationResult

BENCHMARK_RULE_CODES = tuple(f"R{code:03d}" for code in range(41, 51))
BENCHMARK_EXPRESSIONS = ("benchmark_rate", "benchmark_low_rate", "cross_hospital_rate")


RULES = [
    # ============================================
    # GROUP 1: BASIC LOGIC (R001-R020)
    # ============================================
    {
        "code": "R001",
        "name": "Total Deliveries >= Normal Vaginal + Assisted Vaginal + Caesarean Sections",
        "rule_type": "LOGIC",
        "severity": "HIGH",
        "category": "BASIC_LOGIC",
        "expression_type": "compare",
        "params": json.dumps({"left": {"codes": ["2"], "agg": "single"}, "right": {"codes": ["3", "4", "5"], "agg": "sum"}, "op": ">="}),
        "description": "Total Deliveries must be >= sum of NVD + Assisted + C-sections",
    },
    {
        "code": "R002",
        "name": "Primigravida + Multigravida ≈ Total Deliveries",
        "rule_type": "LOGIC",
        "severity": "MEDIUM",
        "category": "BASIC_LOGIC",
        "expression_type": "compare",
        "params": json.dumps({"left": {"codes": ["2"], "agg": "single"}, "right": {"codes": ["2.a", "2.b"], "agg": "sum"}, "op": "="}),
        "description": "Sum of Primigravida and Multigravida should equal Total Deliveries",
    },
    {
        "code": "R003",
        "name": "Age group sum ≈ Total Deliveries",
        "rule_type": "LOGIC",
        "severity": "LOW",
        "category": "BASIC_LOGIC",
        "expression_type": "compare",
        "params": json.dumps({"left": {"codes": ["2"], "agg": "single"}, "right": {"codes": ["2.c", "2.d", "2.e", "2.f", "2.g", "2.h", "2.i", "2.j"], "agg": "sum"}, "op": "="}),
        "description": "Sum of all age groups should equal Total Deliveries",
    },
    {
        "code": "R004",
        "name": "In-facility + Out-of-facility ≈ Total Deliveries",
        "rule_type": "LOGIC",
        "severity": "HIGH",
        "category": "BASIC_LOGIC",
        "expression_type": "compare",
        "params": json.dumps({"left": {"codes": ["2"], "agg": "single"}, "right": {"codes": ["2.k", "2.l"], "agg": "sum"}, "op": "="}),
        "description": "Sum of in-facility and out-of-facility deliveries should equal Total Deliveries",
    },
    {
        "code": "R005",
        "name": "Low Risk + High Risk ≈ Total Deliveries",
        "rule_type": "LOGIC",
        "severity": "MEDIUM",
        "category": "BASIC_LOGIC",
        "expression_type": "compare",
        "params": json.dumps({"left": {"codes": ["2"], "agg": "single"}, "right": {"codes": ["2.m", "2.n"], "agg": "sum"}, "op": "="}),
        "description": "Sum of low risk and high risk deliveries should equal Total Deliveries",
    },
    {
        "code": "R006",
        "name": "Emergency + Planned C/S = Total C-sections",
        "rule_type": "LOGIC",
        "severity": "HIGH",
        "category": "BASIC_LOGIC",
        "expression_type": "compare",
        "params": json.dumps({"left": {"codes": ["5"], "agg": "single"}, "right": {"codes": ["5.b.1", "5.b.2"], "agg": "sum"}, "op": "="}),
        "description": "Sum of Emergency and Planned C/S should equal total Caesarean Sections",
    },
    {
        "code": "R007",
        "name": "Primary + Repeat C/S = Total C-sections",
        "rule_type": "LOGIC",
        "severity": "HIGH",
        "category": "BASIC_LOGIC",
        "expression_type": "compare",
        "params": json.dumps({"left": {"codes": ["5"], "agg": "single"}, "right": {"codes": ["5.c", "5.d"], "agg": "sum"}, "op": "="}),
        "description": "Sum of Primary and Repeat C/S should equal total Caesarean Sections",
    },
    {
        "code": "R008",
        "name": "Emergency C/S <= Total C-sections",
        "rule_type": "LOGIC",
        "severity": "HIGH",
        "category": "BASIC_LOGIC",
        "expression_type": "compare",
        "params": json.dumps({"left": {"codes": ["5.b.1"], "agg": "single"}, "right": {"codes": ["5"], "agg": "single"}, "op": "<="}),
        "description": "Emergency C/S must not exceed total Caesarean Sections",
    },
    {
        "code": "R009",
        "name": "Planned C/S <= Total C-sections",
        "rule_type": "LOGIC",
        "severity": "HIGH",
        "category": "BASIC_LOGIC",
        "expression_type": "compare",
        "params": json.dumps({"left": {"codes": ["5.b.2"], "agg": "single"}, "right": {"codes": ["5"], "agg": "single"}, "op": "<="}),
        "description": "Planned C/S must not exceed total Caesarean Sections",
    },
    {
        "code": "R010",
        "name": "Repeat C/S <= Total C-sections",
        "rule_type": "LOGIC",
        "severity": "HIGH",
        "category": "BASIC_LOGIC",
        "expression_type": "compare",
        "params": json.dumps({"left": {"codes": ["5.d"], "agg": "single"}, "right": {"codes": ["5"], "agg": "single"}, "op": "<="}),
        "description": "Repeat C/S must not exceed total Caesarean Sections",
    },
    {
        "code": "R011",
        "name": "Male + Female + Unknown = Live Births",
        "rule_type": "LOGIC",
        "severity": "HIGH",
        "category": "BASIC_LOGIC",
        "expression_type": "compare",
        "params": json.dumps({"left": {"codes": ["6"], "agg": "single"}, "right": {"codes": ["6.a", "6.b", "6.c"], "agg": "sum"}, "op": "="}),
        "description": "Sum of Male + Female + Unknown sex should equal Live Births",
    },
    {
        "code": "R012",
        "name": "Multiple Pregnancy <= Live Births",
        "rule_type": "LOGIC",
        "severity": "MEDIUM",
        "category": "BASIC_LOGIC",
        "expression_type": "compare",
        "params": json.dumps({"left": {"codes": ["6.d"], "agg": "single"}, "right": {"codes": ["6"], "agg": "single"}, "op": "<="}),
        "description": "Multiple pregnancy count must not exceed Live Births",
    },
    {
        "code": "R013",
        "name": "Twins/Multiples count <= Live Births",
        "rule_type": "LOGIC",
        "severity": "MEDIUM",
        "category": "BASIC_LOGIC",
        "expression_type": "compare",
        "params": json.dumps({"left": {"codes": ["6.e"], "agg": "single"}, "right": {"codes": ["6"], "agg": "single"}, "op": "<="}),
        "description": "Number of twins/multiples must not exceed Live Births",
    },
    {
        "code": "R014",
        "name": "Preterm Births <= Live Births",
        "rule_type": "LOGIC",
        "severity": "HIGH",
        "category": "BASIC_LOGIC",
        "expression_type": "compare",
        "params": json.dumps({"left": {"codes": ["6.f"], "agg": "single"}, "right": {"codes": ["6"], "agg": "single"}, "op": "<="}),
        "description": "Preterm births must not exceed Live Births",
    },
    {
        "code": "R015",
        "name": "Low Birth Weight <= Live Births",
        "rule_type": "LOGIC",
        "severity": "HIGH",
        "category": "BASIC_LOGIC",
        "expression_type": "compare",
        "params": json.dumps({"left": {"codes": ["6.g"], "agg": "single"}, "right": {"codes": ["6"], "agg": "single"}, "op": "<="}),
        "description": "Low birth weight count must not exceed Live Births",
    },
    {
        "code": "R016",
        "name": "Fresh + Macerated Stillbirth = Fetal Deaths >24w",
        "rule_type": "LOGIC",
        "severity": "HIGH",
        "category": "BASIC_LOGIC",
        "expression_type": "compare",
        "params": json.dumps({"left": {"codes": ["7"], "agg": "single"}, "right": {"codes": ["7.a", "7.b"], "agg": "sum"}, "op": "="}),
        "description": "Sum of fresh and macerated stillbirth should equal Fetal Deaths >24 weeks",
    },
    {
        "code": "R017",
        "name": "First + Second Trimester = Abortions ≤24w",
        "rule_type": "LOGIC",
        "severity": "MEDIUM",
        "category": "BASIC_LOGIC",
        "expression_type": "compare",
        "params": json.dumps({"left": {"codes": ["8"], "agg": "single"}, "right": {"codes": ["8.a", "8.b"], "agg": "sum"}, "op": "="}),
        "description": "Sum of first and second trimester abortions should equal total Abortions",
    },
    {
        "code": "R018",
        "name": "Fetal Deaths <= Total Deliveries",
        "rule_type": "LOGIC",
        "severity": "HIGH",
        "category": "BASIC_LOGIC",
        "expression_type": "compare",
        "params": json.dumps({"left": {"codes": ["7"], "agg": "single"}, "right": {"codes": ["2"], "agg": "single"}, "op": "<="}),
        "description": "Fetal deaths must not exceed Total Deliveries",
    },
    {
        "code": "R019",
        "name": "Abortions <= Total Deliveries",
        "rule_type": "LOGIC",
        "severity": "MEDIUM",
        "category": "BASIC_LOGIC",
        "expression_type": "compare",
        "params": json.dumps({"left": {"codes": ["8"], "agg": "single"}, "right": {"codes": ["2"], "agg": "single"}, "op": "<="}),
        "description": "Abortions must not exceed Total Deliveries",
    },
    {
        "code": "R020",
        "name": "Congenital Anomalies <= Live Births",
        "rule_type": "LOGIC",
        "severity": "MEDIUM",
        "category": "BASIC_LOGIC",
        "expression_type": "compare",
        "params": json.dumps({"left": {"codes": ["9"], "agg": "single"}, "right": {"codes": ["6"], "agg": "single"}, "op": "<="}),
        "description": "Congenital anomalies must not exceed Live Births",
    },
    # ============================================
    # GROUP 2: CLINICAL CONSISTENCY (R021-R040)
    # ============================================
    {
        "code": "R021",
        "name": "Postpartum Hemorrhage <= Hemorrhage",
        "rule_type": "CLINICAL",
        "severity": "HIGH",
        "category": "CLINICAL_CONSISTENCY",
        "expression_type": "compare",
        "params": json.dumps({"left": {"codes": ["10.a.1"], "agg": "single"}, "right": {"codes": ["10.a"], "agg": "single"}, "op": "<="}),
        "description": "Postpartum hemorrhage must not exceed total Hemorrhage",
    },
    {
        "code": "R022",
        "name": "Antepartum Hemorrhage <= Hemorrhage",
        "rule_type": "CLINICAL",
        "severity": "HIGH",
        "category": "CLINICAL_CONSISTENCY",
        "expression_type": "compare",
        "params": json.dumps({"left": {"codes": ["10.a.2"], "agg": "single"}, "right": {"codes": ["10.a"], "agg": "single"}, "op": "<="}),
        "description": "Antepartum hemorrhage must not exceed total Hemorrhage",
    },
    {
        "code": "R023",
        "name": "Early Pregnancy Hemorrhage <= Hemorrhage",
        "rule_type": "CLINICAL",
        "severity": "HIGH",
        "category": "CLINICAL_CONSISTENCY",
        "expression_type": "compare",
        "params": json.dumps({"left": {"codes": ["10.a.3"], "agg": "single"}, "right": {"codes": ["10.a"], "agg": "single"}, "op": "<="}),
        "description": "Early pregnancy hemorrhage must not exceed total Hemorrhage",
    },
    {
        "code": "R024",
        "name": "Primary + Secondary Severe PPH = Postpartum Hemorrhage",
        "rule_type": "CLINICAL",
        "severity": "MEDIUM",
        "category": "CLINICAL_CONSISTENCY",
        "expression_type": "compare",
        "params": json.dumps({"left": {"codes": ["10.a.1"], "agg": "single"}, "right": {"codes": ["10.a.1.1", "10.a.1.2"], "agg": "sum"}, "op": "="}),
        "description": "Sum of primary and secondary severe PPH must equal Postpartum Hemorrhage",
    },
    {
        "code": "R025",
        "name": "Placental Abruption + Previa/Accreta = Antepartum Hemorrhage",
        "rule_type": "CLINICAL",
        "severity": "MEDIUM",
        "category": "CLINICAL_CONSISTENCY",
        "expression_type": "compare",
        "params": json.dumps({"left": {"codes": ["10.a.2"], "agg": "single"}, "right": {"codes": ["10.a.2.1", "10.a.2.2"], "agg": "sum"}, "op": "="}),
        "description": "Sum of placental abruption and previa/accreta must equal Antepartum Hemorrhage",
    },
    {
        "code": "R026",
        "name": "Ectopic + Abortion Bleeding + Molar = Early Pregnancy Hemorrhage",
        "rule_type": "CLINICAL",
        "severity": "MEDIUM",
        "category": "CLINICAL_CONSISTENCY",
        "expression_type": "compare",
        "params": json.dumps({"left": {"codes": ["10.a.3"], "agg": "single"}, "right": {"codes": ["10.a.3.1", "10.a.3.2", "10.a.3.3"], "agg": "sum"}, "op": "="}),
        "description": "Sum of ectopic, abortion bleeding, and molar must equal Early Pregnancy Hemorrhage",
    },
    {
        "code": "R027",
        "name": "Severe Preeclampsia <= Hypertensive Disorders",
        "rule_type": "CLINICAL",
        "severity": "HIGH",
        "category": "CLINICAL_CONSISTENCY",
        "expression_type": "compare",
        "params": json.dumps({"left": {"codes": ["10.e.1"], "agg": "single"}, "right": {"codes": ["10.e"], "agg": "single"}, "op": "<="}),
        "description": "Severe preeclampsia must not exceed total Hypertensive Disorders",
    },
    {
        "code": "R028",
        "name": "HELLP Syndrome <= Hypertensive Disorders",
        "rule_type": "CLINICAL",
        "severity": "HIGH",
        "category": "CLINICAL_CONSISTENCY",
        "expression_type": "compare",
        "params": json.dumps({"left": {"codes": ["10.e.2"], "agg": "single"}, "right": {"codes": ["10.e"], "agg": "single"}, "op": "<="}),
        "description": "HELLP syndrome must not exceed total Hypertensive Disorders",
    },
    {
        "code": "R029",
        "name": "Eclampsia <= Hypertensive Disorders",
        "rule_type": "CLINICAL",
        "severity": "HIGH",
        "category": "CLINICAL_CONSISTENCY",
        "expression_type": "compare",
        "params": json.dumps({"left": {"codes": ["10.e.3"], "agg": "single"}, "right": {"codes": ["10.e"], "agg": "single"}, "op": "<="}),
        "description": "Eclampsia must not exceed total Hypertensive Disorders",
    },
    {
        "code": "R030",
        "name": "Severe Preeclampsia + HELLP + Eclampsia = Hypertensive Disorders",
        "rule_type": "CLINICAL",
        "severity": "HIGH",
        "category": "CLINICAL_CONSISTENCY",
        "expression_type": "compare",
        "params": json.dumps({"left": {"codes": ["10.e"], "agg": "single"}, "right": {"codes": ["10.e.1", "10.e.2", "10.e.3"], "agg": "sum"}, "op": "="}),
        "description": "Sum of severe preeclampsia, HELLP, and eclampsia must equal Hypertensive Disorders",
    },
    {
        "code": "R031",
        "name": "Hemorrhage <= Severe Maternal Morbidity",
        "rule_type": "CLINICAL",
        "severity": "HIGH",
        "category": "CLINICAL_CONSISTENCY",
        "expression_type": "compare",
        "params": json.dumps({"left": {"codes": ["10.a"], "agg": "single"}, "right": {"codes": ["10"], "agg": "single"}, "op": "<="}),
        "description": "Hemorrhage must not exceed total Severe Maternal Morbidity",
    },
    {
        "code": "R032",
        "name": "Hypertensive Disorders <= Severe Maternal Morbidity",
        "rule_type": "CLINICAL",
        "severity": "HIGH",
        "category": "CLINICAL_CONSISTENCY",
        "expression_type": "compare",
        "params": json.dumps({"left": {"codes": ["10.e"], "agg": "single"}, "right": {"codes": ["10"], "agg": "single"}, "op": "<="}),
        "description": "Hypertensive disorders must not exceed total Severe Maternal Morbidity",
    },
    {
        "code": "R033",
        "name": "Sepsis <= Severe Maternal Morbidity",
        "rule_type": "CLINICAL",
        "severity": "HIGH",
        "category": "CLINICAL_CONSISTENCY",
        "expression_type": "compare",
        "params": json.dumps({"left": {"codes": ["10.f"], "agg": "single"}, "right": {"codes": ["10"], "agg": "single"}, "op": "<="}),
        "description": "Sepsis must not exceed total Severe Maternal Morbidity",
    },
    {
        "code": "R034",
        "name": "Unplanned ICU Admission <= Severe Maternal Morbidity",
        "rule_type": "CLINICAL",
        "severity": "HIGH",
        "category": "CLINICAL_CONSISTENCY",
        "expression_type": "compare",
        "params": json.dumps({"left": {"codes": ["10.m"], "agg": "single"}, "right": {"codes": ["10"], "agg": "single"}, "op": "<="}),
        "description": "Unplanned ICU admission must not exceed total Severe Maternal Morbidity",
    },
    {
        "code": "R035",
        "name": "Hysterectomy <= Severe Maternal Morbidity",
        "rule_type": "CLINICAL",
        "severity": "HIGH",
        "category": "CLINICAL_CONSISTENCY",
        "expression_type": "compare",
        "params": json.dumps({"left": {"codes": ["10.d"], "agg": "single"}, "right": {"codes": ["10"], "agg": "single"}, "op": "<="}),
        "description": "Hysterectomy must not exceed total Severe Maternal Morbidity",
    },
    {
        "code": "R036",
        "name": "Relaparotomy <= Severe Maternal Morbidity",
        "rule_type": "CLINICAL",
        "severity": "HIGH",
        "category": "CLINICAL_CONSISTENCY",
        "expression_type": "compare",
        "params": json.dumps({"left": {"codes": ["10.c"], "agg": "single"}, "right": {"codes": ["10"], "agg": "single"}, "op": "<="}),
        "description": "Relaparotomy must not exceed total Severe Maternal Morbidity",
    },
    {
        "code": "R037",
        "name": "Uterine Rupture <= Severe Maternal Morbidity",
        "rule_type": "CLINICAL",
        "severity": "HIGH",
        "category": "CLINICAL_CONSISTENCY",
        "expression_type": "compare",
        "params": json.dumps({"left": {"codes": ["10.b"], "agg": "single"}, "right": {"codes": ["10"], "agg": "single"}, "op": "<="}),
        "description": "Uterine rupture must not exceed total Severe Maternal Morbidity",
    },
    {
        "code": "R038",
        "name": "Anaesthesia Complications <= Severe Maternal Morbidity",
        "rule_type": "CLINICAL",
        "severity": "MEDIUM",
        "category": "CLINICAL_CONSISTENCY",
        "expression_type": "compare",
        "params": json.dumps({"left": {"codes": ["10.l"], "agg": "single"}, "right": {"codes": ["10"], "agg": "single"}, "op": "<="}),
        "description": "Anaesthesia complications must not exceed total Severe Maternal Morbidity",
    },
    {
        "code": "R039",
        "name": "Cardiac ICU Admission <= Severe Maternal Morbidity",
        "rule_type": "CLINICAL",
        "severity": "HIGH",
        "category": "CLINICAL_CONSISTENCY",
        "expression_type": "compare",
        "params": json.dumps({"left": {"codes": ["10.h"], "agg": "single"}, "right": {"codes": ["10"], "agg": "single"}, "op": "<="}),
        "description": "Cardiac ICU admission must not exceed total Severe Maternal Morbidity",
    },
    {
        "code": "R040",
        "name": "Renal Failure/Dialysis <= Severe Maternal Morbidity",
        "rule_type": "CLINICAL",
        "severity": "HIGH",
        "category": "CLINICAL_CONSISTENCY",
        "expression_type": "compare",
        "params": json.dumps({"left": {"codes": ["10.i"], "agg": "single"}, "right": {"codes": ["10"], "agg": "single"}, "op": "<="}),
        "description": "Renal failure/dialysis must not exceed total Severe Maternal Morbidity",
    },
    # ============================================
    # GROUP 3: TREND & DATA QUALITY (R051-R060)
    # ============================================
    {
        "code": "R051",
        "name": "Deliveries > 2x previous month",
        "rule_type": "DATA_QUALITY",
        "severity": "HIGH",
        "category": "TREND_DATA_QUALITY",
        "expression_type": "trend",
        "params": json.dumps({"direction": "over", "factor": 2.0, "codes": ["2"]}),
        "description": "Current month deliveries exceed 2x previous month - investigate",
    },
    {
        "code": "R052",
        "name": "Deliveries < 50% of previous month",
        "rule_type": "DATA_QUALITY",
        "severity": "HIGH",
        "category": "TREND_DATA_QUALITY",
        "expression_type": "trend",
        "params": json.dumps({"direction": "under", "factor": 0.5, "codes": ["2"]}),
        "description": "Current month deliveries dropped below 50% of previous month - investigate",
    },
    {
        "code": "R053",
        "name": "Live Births > 2x previous month",
        "rule_type": "DATA_QUALITY",
        "severity": "HIGH",
        "category": "TREND_DATA_QUALITY",
        "expression_type": "trend",
        "params": json.dumps({"direction": "over", "factor": 2.0, "codes": ["6"]}),
        "description": "Current month live births exceed 2x previous month - investigate",
    },
    {
        "code": "R054",
        "name": "Maternal Deaths increased by >300%",
        "rule_type": "DATA_QUALITY",
        "severity": "CRITICAL",
        "category": "TREND_DATA_QUALITY",
        "expression_type": "trend",
        "params": json.dumps({"direction": "over", "factor": 4.0, "codes": ["11"]}),
        "description": "Maternal deaths increased by more than 300% compared to previous month",
    },
    {
        "code": "R055",
        "name": "Neonatal Deaths increased by >300%",
        "rule_type": "DATA_QUALITY",
        "severity": "CRITICAL",
        "category": "TREND_DATA_QUALITY",
        "expression_type": "trend",
        "params": json.dumps({"direction": "over", "factor": 4.0, "codes": ["17"]}),
        "description": "Neonatal deaths increased by more than 300% compared to previous month",
    },
    {
        "code": "R056",
        "name": "Negative indicator value found",
        "rule_type": "DATA_QUALITY",
        "severity": "HIGH",
        "category": "TREND_DATA_QUALITY",
        "expression_type": "value_check",
        "params": json.dumps({"checks": [{"kind": "negative", "codes": ["2", "3", "4", "5", "6", "7", "8", "10", "11", "16", "17"]}]}),
        "description": "Any indicator value is negative (counts should be >= 0)",
    },
    {
        "code": "R057",
        "name": "Decimal value for count indicator",
        "rule_type": "DATA_QUALITY",
        "severity": "LOW",
        "category": "TREND_DATA_QUALITY",
        "expression_type": "value_check",
        "params": json.dumps({"checks": [{"kind": "decimal", "codes": ["2", "3", "4", "5", "6", "7", "8", "10", "11", "16", "17"]}]}),
        "description": "Any indicator value is a decimal (counts should be integers)",
    },
    {
        "code": "R058",
        "name": "Missing Total Deliveries",
        "rule_type": "DATA_QUALITY",
        "severity": "HIGH",
        "category": "TREND_DATA_QUALITY",
        "expression_type": "value_check",
        "params": json.dumps({"checks": [{"kind": "missing", "codes": ["2"]}]}),
        "description": "Total Deliveries indicator is missing",
    },
    {
        "code": "R059",
        "name": "Missing Live Births",
        "rule_type": "DATA_QUALITY",
        "severity": "HIGH",
        "category": "TREND_DATA_QUALITY",
        "expression_type": "value_check",
        "params": json.dumps({"checks": [{"kind": "missing", "codes": ["6"]}]}),
        "description": "Live Births indicator is missing",
    },
    {
        "code": "R060",
        "name": "All indicators zero (possible non-operational facility)",
        "rule_type": "DATA_QUALITY",
        "severity": "CRITICAL",
        "category": "TREND_DATA_QUALITY",
        "expression_type": "value_check",
        "params": json.dumps({"checks": [{"kind": "all_zero", "codes": ["2", "3", "4", "5", "6", "7", "8", "10", "11", "16", "17"]}]}),
        "description": "All key indicators are zero for a working facility - data may be missing",
    },
    {
        "code": "R061",
        "name": "Severe Maternal Morbidity (SMM) = Hemorrhage + Uterine Rupture + Relaparotomy + Hysterectomy + Hypertensive Disorders + Sepsis + Respiratory Failure + Cardiac ICU + Renal Failure + Thromboembolism + Neurological Complications + Anaesthesia Complications + Unplanned ICU + Self-Harm/Suicide + Other Morbidity",
        "rule_type": "CLINICAL",
        "severity": "HIGH",
        "category": "CLINICAL_LOGIC",
        "expression_type": "compare",
        "params": json.dumps({"left": {"codes": ["10"], "agg": "single"}, "right": {"codes": ["10.a", "10.b", "10.c", "10.d", "10.e", "10.f", "10.g", "10.h", "10.i", "10.j", "10.k", "10.l", "10.m", "10.n", "10.o"], "agg": "sum"}, "op": "="}),
        "description": "Severe Maternal Morbidity must equal the sum of all its sub-indicators (Hemorrhage through Other)",
    },
    {
        "code": "R062",
        "name": "Respiratory Failure/ICU Ventilation <= SMM",
        "rule_type": "CLINICAL",
        "severity": "HIGH",
        "category": "CLINICAL_LOGIC",
        "expression_type": "compare",
        "params": json.dumps({"left": {"codes": ["10.g"], "agg": "single"}, "right": {"codes": ["10"], "agg": "single"}, "op": "<="}),
        "description": "Respiratory failure/ICU ventilation cases must not exceed total SMM",
    },
    {
        "code": "R063",
        "name": "Thromboembolism <= SMM",
        "rule_type": "CLINICAL",
        "severity": "HIGH",
        "category": "CLINICAL_LOGIC",
        "expression_type": "compare",
        "params": json.dumps({"left": {"codes": ["10.j"], "agg": "single"}, "right": {"codes": ["10"], "agg": "single"}, "op": "<="}),
        "description": "Thromboembolism cases must not exceed total SMM",
    },
    {
        "code": "R064",
        "name": "Neurological Complications <= SMM",
        "rule_type": "CLINICAL",
        "severity": "HIGH",
        "category": "CLINICAL_LOGIC",
        "expression_type": "compare",
        "params": json.dumps({"left": {"codes": ["10.k"], "agg": "single"}, "right": {"codes": ["10"], "agg": "single"}, "op": "<="}),
        "description": "Neurological complication cases must not exceed total SMM",
    },
    {
        "code": "R065",
        "name": "Self-Harm/Suicide Attempt <= SMM",
        "rule_type": "CLINICAL",
        "severity": "HIGH",
        "category": "CLINICAL_LOGIC",
        "expression_type": "compare",
        "params": json.dumps({"left": {"codes": ["10.n"], "agg": "single"}, "right": {"codes": ["10"], "agg": "single"}, "op": "<="}),
        "description": "Self-harm/suicide attempt cases must not exceed total SMM",
    },
    {
        "code": "R066",
        "name": "Other Morbidity <= SMM",
        "rule_type": "CLINICAL",
        "severity": "MEDIUM",
        "category": "CLINICAL_LOGIC",
        "expression_type": "compare",
        "params": json.dumps({"left": {"codes": ["10.o"], "agg": "single"}, "right": {"codes": ["10"], "agg": "single"}, "op": "<="}),
        "description": "Other morbidity conditions must not exceed total SMM",
    },
    {
        "code": "R067",
        "name": "Hemorrhage = Postpartum + Antepartum + Early Pregnancy Hemorrhage + Non-Obstetric Bleeding + Uterine Inversion/Other",
        "rule_type": "CLINICAL",
        "severity": "HIGH",
        "category": "CLINICAL_CONSISTENCY",
        "expression_type": "compare",
        "params": json.dumps({"left": {"codes": ["10.a"], "agg": "single"}, "right": {"codes": ["10.a.1", "10.a.2", "10.a.3", "10.a.5", "10.a.6"], "agg": "sum"}, "op": "="}),
        "description": "Hemorrhage must equal the sum of all its hemorrhage sub-types",
    },
    {
        "code": "R068",
        "name": "Thromboembolism = Pulmonary Embolism + Confirmed Embolism + Amniotic Fluid Embolism",
        "rule_type": "CLINICAL",
        "severity": "HIGH",
        "category": "CLINICAL_CONSISTENCY",
        "expression_type": "compare",
        "params": json.dumps({"left": {"codes": ["10.j"], "agg": "single"}, "right": {"codes": ["10.j.1", "10.j.2", "10.j.3"], "agg": "sum"}, "op": "="}),
        "description": "Thromboembolism must equal the sum of all its embolism sub-types",
    },
    # ============================================
    # GROUP 6: STRICT & FACTOR COMPARISONS (R069-R071)
    # ============================================
    {
        "code": "R069",
        "name": "Live Births <= 105% of Total Deliveries",
        "rule_type": "LOGIC",
        "severity": "MEDIUM",
        "category": "BASIC_LOGIC",
        "expression_type": "compare",
        "params": json.dumps({"left": {"codes": ["2"], "agg": "single"}, "right": {"codes": ["6"], "agg": "sum"}, "op": ">=", "factor": 1.05}),
        "description": "Live Births may slightly exceed Total Deliveries (twins/multiples) but must not exceed 105% of them",
    },
    {
        "code": "R070",
        "name": "Total Deliveries > Fetal Deaths (strict)",
        "rule_type": "LOGIC",
        "severity": "HIGH",
        "category": "BASIC_LOGIC",
        "expression_type": "compare",
        "params": json.dumps({"left": {"codes": ["2"], "agg": "single"}, "right": {"codes": ["7"], "agg": "sum"}, "op": ">"}),
        "description": "Total Deliveries must be strictly greater than Fetal Deaths — equality would mean every delivery was a stillbirth",
    },
    {
        "code": "R071",
        "name": "Neonatal Deaths < Live Births (strict)",
        "rule_type": "CLINICAL",
        "severity": "HIGH",
        "category": "CLINICAL_CONSISTENCY",
        "expression_type": "compare",
        "params": json.dumps({"left": {"codes": ["17"], "agg": "single"}, "right": {"codes": ["6"], "agg": "single"}, "op": "<"}),
        "description": "Neonatal Deaths must be strictly less than Live Births — equality or more is clinically impossible",
    },
    # ============================================
    # GROUP 7: FORMULA EXPRESSIONS (R072-R076)
    # ============================================
    {
        "code": "R072",
        "name": "Twins formula: ({6.e} * 2) - {7} = {6}",
        "rule_type": "LOGIC",
        "severity": "MEDIUM",
        "category": "BASIC_LOGIC",
        "expression_type": "formula",
        "params": json.dumps({"formula": "({6.e} * 2) - {7}", "target": "6"}),
        "description": "(Number of twins/multiples * 2) - Stillbirths >24w should equal Live Births",
    },
    {
        "code": "R073",
        "name": "Stillbirths <= Live Births",
        "rule_type": "LOGIC",
        "severity": "MEDIUM",
        "category": "BASIC_LOGIC",
        "expression_type": "formula",
        "params": json.dumps({"formula": "{7}", "target": "6", "op": "<="}),
        "description": "Stillbirths >24w must not exceed Live Births — a stillbirth-to-live-birth ratio above 1 flags implausible data",
    },
    {
        "code": "R074",
        "name": "Maternal Deaths < Total Deliveries (strict)",
        "rule_type": "CLINICAL",
        "severity": "CRITICAL",
        "category": "CLINICAL_CONSISTENCY",
        "expression_type": "formula",
        "params": json.dumps({"formula": "{11}", "target": "2", "op": "<"}),
        "description": "Maternal Deaths must be strictly less than Total Deliveries — equality is clinically impossible",
    },
    {
        "code": "R075",
        "name": "Adolescent deliveries < 50% of total",
        "rule_type": "CLINICAL",
        "severity": "LOW",
        "category": "PLAUSIBILITY",
        "expression_type": "formula",
        "params": json.dumps({"formula": "({2.c} + {2.d})", "target": "2", "op": "<"}),
        "description": "(<10y + 10-19y deliveries) must be strictly below Total Deliveries — an adolescent share at or above 50% flags implausible data",
    },
    {
        "code": "R076",
        "name": "SMM complications < 25% of deliveries",
        "rule_type": "CLINICAL",
        "severity": "MEDIUM",
        "category": "PLAUSIBILITY",
        "expression_type": "formula",
        "params": json.dumps({"formula": "{10} * 4", "target": "2", "op": "<"}),
        "description": "4 × SMM complications must be strictly below Total Deliveries — a severe-morbidity share at or above 25% flags implausible data",
    },
    {
        "code": "R078",
        "name": "Live Births + Stillbirths = Total Deliveries + (Babies from multiples - Multiple pregnancies)",
        "rule_type": "LOGIC",
        "severity": "HIGH",
        "category": "BASIC_LOGIC",
        "expression_type": "formula",
        # 6 + 7 = 2 + ({6.e} - {6.d})  ⇔  2 = 6 + 7 - ({6.e} - {6.d})
        "params": json.dumps({"formula": "{6} + {7} - ({6.e} - {6.d})", "target": "2", "op": "="}),
        "description": "Live Births (6) + Stillbirths >24w (7) must equal Total Deliveries (2) + (Babies from multiples (6.e) − Multiple pregnancies (6.d)). Each delivery is one mother, so the extra babies of a multiple pregnancy are the only births that can exceed the delivery count; an unreported indicator counts as 0.",
    },
]


def remove_benchmark_validation_data(session):
    """Remove legacy benchmark validations and refresh affected quality scores."""
    benchmark_rule_filter = or_(
        func.upper(Rule.rule_type) == "BENCHMARK",
        func.upper(Rule.category) == "STATISTICAL_BENCHMARK",
        func.lower(Rule.expression_type).in_(BENCHMARK_EXPRESSIONS),
        Rule.code.in_(BENCHMARK_RULE_CODES),
    )
    benchmark_rule_codes = {
        rule.code for rule in session.query(Rule).filter(benchmark_rule_filter).all()
    } | set(BENCHMARK_RULE_CODES)
    benchmark_codes_for_query = tuple(sorted(benchmark_rule_codes))
    benchmark_result_filter = or_(
        func.upper(ValidationResult.rule_type) == "BENCHMARK",
        ValidationResult.rule_code.in_(benchmark_codes_for_query),
    )
    benchmark_results = (
        session.query(
            ValidationResult.hospital_id,
            ValidationResult.month,
            ValidationResult.rule_code,
        )
        .filter(benchmark_result_filter)
        .all()
    )
    affected_pairs = {(row.hospital_id, row.month) for row in benchmark_results}
    benchmark_rule_codes.update(row.rule_code for row in benchmark_results)
    removed_results = (
        session.query(ValidationResult)
        .filter(benchmark_result_filter)
        .delete(synchronize_session=False)
    )
    removed_rules = (
        session.query(Rule)
        .filter(benchmark_rule_filter)
        .delete(synchronize_session=False)
    )
    removed_settings = (
        session.query(AppConfig)
        .filter(AppConfig.key.in_(("cs_rate_threshold", "nvd_rate_threshold")))
        .delete(synchronize_session=False)
    )

    if affected_pairs:
        is_benchmark = case(
            (benchmark_result_filter, 1),
            else_=0,
        )
        grouped_results = (
            session.query(
                ValidationResult.hospital_id,
                ValidationResult.month,
                ValidationResult.status,
                ValidationResult.severity,
                is_benchmark.label("is_benchmark"),
                func.count().label("count"),
            )
            .filter(tuple_(ValidationResult.hospital_id, ValidationResult.month).in_(tuple(sorted(affected_pairs))))
            .group_by(
                ValidationResult.hospital_id,
                ValidationResult.month,
                ValidationResult.status,
                ValidationResult.severity,
                is_benchmark,
            )
            .all()
        )
        stats_by_pair = {}
        for row in grouped_results:
            stats_by_pair.setdefault((row.hospital_id, row.month), []).append(row)

        from app.config_utils import get_config_dict
        from app.engine.quality.scoring import combine_quality_score

        quality_config = get_config_dict(session, "quality")
        # Keep in step with app.engine.quality.scoring.SEVERITY_WEIGHT_DEFAULTS
        # — CRITICAL included, or a CRITICAL failure would be re-scored with
        # the LOW weight (the bug this map was missing).
        severity_weights = {
            "CRITICAL": float(quality_config.get("severity_critical", 1)),
            "HIGH": float(quality_config.get("severity_high", 3)),
            "MEDIUM": float(quality_config.get("severity_medium", 2)),
            "LOW": float(quality_config.get("severity_low", 1)),
        }
        scores = (
            session.query(QualityScore)
            .filter(tuple_(QualityScore.hospital_id, QualityScore.month).in_(tuple(sorted(affected_pairs))))
            .all()
        )
        for score in scores:
            non_benchmark = [
                row for row in stats_by_pair.get((score.hospital_id, score.month), [])
                if not row.is_benchmark
            ]
            total = sum(row.count for row in non_benchmark)
            passed = sum(row.count for row in non_benchmark if row.status.upper() == "PASS")
            fail_weight = sum(
                severity_weights.get((row.severity or "").upper(), 1) * row.count
                for row in non_benchmark
                if row.status.upper() == "FAIL"
            )
            total_weight = sum(
                severity_weights.get((row.severity or "").upper(), 1) * row.count
                for row in non_benchmark
            )
            rule_compliance = 100.0 * passed / total if total else 100.0
            consistency = 100.0 * (1.0 - fail_weight / total_weight) if total_weight else 100.0
            score.rule_compliance = round(rule_compliance, 1)
            score.consistency = round(consistency, 1)
            score.score = combine_quality_score(
                rule_compliance,
                score.completeness,
                consistency,
                score.outlier_penalty,
                quality_config,
            )
            if score.issues:
                issues = json.loads(score.issues)
                if not isinstance(issues, list):
                    raise ValueError(f"QualityScore {score.id} issues must be a JSON list")
                score.issues = json.dumps(
                    [
                        issue for issue in issues
                        if not isinstance(issue, str)
                        or issue.split(":", 1)[0].strip() not in benchmark_rule_codes
                    ],
                    ensure_ascii=False,
                )

    return removed_rules, removed_results, removed_settings


def seed_rules(session=None):
    """Seed rules into the database. If no session given, creates one.

    Existing rows are left untouched; only rules whose code is missing from the
    DB are inserted. This keeps the Rules Manager up to date as SUM_RULE_SPECS
    grows without overwriting user edits — including the name and description,
    which the Rules Manager owns once the row exists. The one exception is a
    blank description: that is not an edit, so it is filled from the catalog
    (a rule created through the API otherwise stays undescribed in every UI).
    """
    own_session = session is None
    if own_session:
        init_db()
        session = SessionLocal()
    try:
        removed_rules, removed_failures, removed_settings = remove_benchmark_validation_data(session)
        existing = {r.code: r for r in session.query(Rule).all()}
        added = 0
        backfilled = 0
        for r in RULES:
            row = existing.get(r["code"])
            if row is not None and not (row.description or "").strip() and r["description"]:
                # A blank description is not a user edit (rules created through
                # the API can land with description=""): fill it from the
                # catalog so the Rules Manager drawer and edit form explain what
                # the rule checks. Existing non-blank text is never overwritten.
                row.description = r["description"]
                backfilled += 1
        for idx, r in enumerate(RULES):
            if r["code"] not in existing:
                rule = Rule(
                    code=r["code"],
                    name=r["name"],
                    rule_type=r["rule_type"],
                    severity=r["severity"],
                    category=r["category"],
                    expression_type=r["expression_type"],
                    params=r["params"],
                    description=r["description"],
                    sort_order=idx,
                )
                session.add(rule)
                added += 1
        if added or backfilled or removed_rules or removed_failures or removed_settings:
            session.commit()
        if own_session:
            total = session.query(Rule).count()
            if added:
                print(f"Added {added} missing rule(s).")
            if backfilled:
                print(f"Filled {backfilled} blank rule description(s).")
            if not added and not backfilled:
                print(f"Rules table is up to date ({total} rules).")
    finally:
        if own_session:
            session.close()


if __name__ == "__main__":
    seed_rules()
