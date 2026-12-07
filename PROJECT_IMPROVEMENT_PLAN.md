
# LifeLink - Comprehensive Project Improvement & Validation Plan

> **Note & System Status**: This document presents a comprehensive audit of the **LifeLink Organ Exchange & Allocation Platform** codebase and outlines a structured engineering roadmap to address faculty feedback:
> *"Features are good, but try to do the validation part. Do real-time testing with doctors/hospitals using large datasets. Specify the model."*

---

## 1. Existing Features (Audited Codebase Overview)

LifeLink is a Django-based multi-portal medical platform designed to coordinate organ donation, matching, and transport logistics.

| Portal / Module | Core Functionality Present | Key Data Models Involved |
| :--- | :--- | :--- |
| **Public Portal (`userapp`)** | Home page, Hospital directory, Donor pledge form, Patient matching search, Certificate search, Order tracking, Contact support. | `Hospital`, `Doctor`, `Organ`, `HospitalOrgan`, `DonationRegistration`, `PatientRegistration`, `OrganOrder` |
| **Admin Panel (`adminapp`)** | Dashboard with metrics & charts, Hospital approval workflow (`HospitalRegistrationRequest`), Donor/Recipient CRUD, Certificate oversight. | `Donor`, `Recipient`, `AdminAccount`, `AdminNotification` |
| **Hospital Panel (`hospitalapp`)** | Dashboard, Organ stock management, Transit status updater, Doctor appointments, CSV report exporter. | `HospitalAccount`, `HospitalLoginLog` |
| **Donor Portal (`donorapp`)** | Donor profile management, Organ donation registration, Screening appointments, Notifications dashboard. | `DonorProfile`, `OrganDonation`, `DonorAppointment`, `DonorNotification` |
| **Patient Portal (`patientapp`)** | Patient profile management, Organ transplant request, Screening appointments, Notifications dashboard. | `PatientProfile`, `OrganRequest`, `PatientAppointment`, `PatientNotification` |

---

## 2. Current Audit Findings: AI/ML & OCR Status (Baseline Assessment)

> [!IMPORTANT]
> **Explicit AI/ML Baseline Declaration**:
> In accordance with faculty review criteria, the codebase was thoroughly inspected for existing artificial intelligence, machine learning, or optical character recognition models.
>
> * **Current OCR Status**: **No real trained OCR model exists in the current codebase.** The lab report file upload function in `userapp/views.py` currently selects a random blood group using `random.choice(["A+", "O+", "B+", "AB+", "A-", "B-"])`.
> * **Current Matching Model Status**: **No machine learning or statistical outcome model exists.** Matching is currently executed using a simple database query filtered by organ name and scored solely on city locality (`score = 100 if same_city else 50`).
> * **Rule Declaration**: Rule-based logic, `random.choice`, hardcoded multipliers, or placeholder functions **are NOT described as AI/ML models** in this project.

### Summary of Audit Problems Identified:

1. **Missing Medical Validation & Compatibility**:
   - Patient search does not enforce ABO/Rh blood group compatibility rules (e.g. O- universal donor, AB+ universal recipient).
   - Organ cold ischemia (preservation time limits) and medical urgency scores are not factored into allocations.
2. **Form & Security Gaps**:
   - Plaintext passwords in custom authentication tables (`UserAccount`, `HospitalAccount`, `DonorAccount`, `PatientAccount`).
   - Lack of strict regex/range validation for Aadhaar (12 digits), phone numbers (10 digits), and donor age restrictions.
3. **Database Setup**:
   - `settings.py` defaults to MySQL (`localhost:3306`), causing `OperationalError 2002` when local MySQL daemon is off. SQLite fallback is required for standalone running.

---

## 3. Recommended AI/ML & OCR Model Architecture

To replace simulated functions with a robust, industry-standard ML and OCR pipeline, the following model specification and methodology will be established:

### A. Optical Character Recognition (OCR) Model
* **Recommended Model**: **Tesseract OCR (LSTM-based neural network model)** integrated via `pytesseract` and PyPDF text extraction.
* **Function**: Scans uploaded diagnostic lab report images (`.jpg`, `.png`) or PDF documents to extract blood group, hemoglobin, serum creatinine, and liver enzyme levels via regex entity extraction.
* **Fallback Rule**: If binary OCR dependencies are unavailable on host machines, an explicit Python regular expression parser parses text reports cleanly, clearly documented as a pattern-matching parser rather than an AI model.

### B. Machine Learning Organ Allocation & Survival Prediction Model
* **Recommended Model**: **XGBoost Classifier / Random Forest Gradient Boosted Ensemble**.
* **Target Objective**: Predict 1-year post-transplant survival probability ($P_{\text{survival}}$) and rank candidate donors for a recipient.
* **Feature Vector**:
  $$\vec{X} = [\text{Donor Age}, \text{Recipient Age}, \text{HLA Mismatch Count}, \text{Cold Ischemia Time (hrs)}, \text{Recipient Urgency Score (MELD/EPTS)}, \text{ABO Compatibility Flag}]$$

### C. Required AI/ML Development & Deployment Methodology
Before claiming model performance or accuracy metrics, the following standard data science methodology must be followed:

1. **Dataset Requirement**: De-identified historical organ transplant registry dataset (e.g., OPTN/UNOS public dataset or synthetic equivalent with 10,000+ patient-donor pairs).
2. **Training & Validation Split**: 80% Training Set, 20% Evaluation Test Set with 5-Fold Stratified Cross-Validation.
3. **Evaluation Metrics**:
   - **Classification Accuracy**, **Precision**, **Recall**, and **ROC-AUC Score** for post-transplant survival prediction.
   - **Mean Absolute Error (MAE)** for waiting time duration estimation.
4. **Deployment Approach**:
   - Model trained in Python (`scikit-learn` / `xgboost`), serialized to `.joblib` format, and loaded dynamically into a dedicated Django engine (`userapp/ml_engine.py`).

### D. Deterministic Allocation Formula: MUCAI Index
Alongside the ML model, LifeLink implements an explicit, transparent rule-based allocation index — **Medical Urgency & Compatibility Allocation Index (MUCAI)**:

$$\text{Priority Score} = w_1 \cdot S_{\text{blood}} + w_2 \cdot S_{\text{urgency}} + w_3 \cdot S_{\text{distance}} + w_4 \cdot S_{\text{waiting\_time}} - w_5 \cdot S_{\text{ischemia}}$$

Where:
* $S_{\text{blood}}$: Hard ABO compatibility filter ($1$ if compatible, $0$ if incompatible).
* $S_{\text{urgency}}$: Urgency tier (Status 1A: 100 pts, Status 1B: 75 pts, Status 2: 50 pts).
* $S_{\text{distance}}$: Proximity score based on inter-city distance ($100 - \text{Distance in km}$).
* $S_{\text{waiting\_time}}$: Days on waiting list ($0.5 \times \text{Days}$).
* $S_{\text{ischemia}}$: Organ decay penalty based on max cold ischemia hours.

---

## 4. Real-World Testing & Verification Protocol

> [!WARNING]
> **Strict Clinical Testing Distinction Policy**:
> To ensure scientific honesty and academic integrity:
> * **No Fabricated Clinical Data**: We will **never fabricate** participant doctor names, hospital clinical trials, patient test results, or real-world validation scores.
> * **Clear Testing Categories**:
>   1. **Synthetic Dataset Testing (Implemented)**: Automated stress testing using programmatically generated synthetic datasets (1,000+ donors, 1,000+ patients) to evaluate algorithm speed, scalability, and ABO compatibility logic.
>   2. **Authorized Clinical Testing (Future Protocol)**: Real-time testing with licensed medical professionals requires Institutional Review Board (IRB) ethics approval, HIPAA/DISHA compliance, and authorized hospital integration.
> * **System Labeling**: LifeLink is presented strictly as an **Educational Prototype & Medical Allocation Simulation Platform**.

---

## 5. Input & Medical Validation Requirements

1. **ABO / Rh Compatibility Validation**:
   - $O^-$: Universal donor for all blood groups.
   - $O^+$: Donates to $O^+, A^+, B^+, AB^+$.
   - $A^-$: Donates to $A^-, A^+, AB^-, AB^+$.
   - $A^+$: Donates to $A^+, AB^+$.
   - $B^-$: Donates to $B^-, B^+, AB^-, AB^+$.
   - $B^+$: Donates to $B^+, AB^+$.
   - $AB^-$: Donates to $AB^-, AB^+$.
   - $AB^+$: Donates only to $AB^+$.
2. **Organ Preservation (Cold Ischemia Time Window)**:
   - Heart: 4 – 6 hours | Lungs: 4 – 8 hours | Liver: 12 – 15 hours | Pancreas: 12 – 24 hours | Kidney: 24 – 48 hours | Cornea: 12 – 24 hours
3. **Strict Form Validation**:
   - Aadhaar Card: Exactly 12 numeric digits (`^\d{12}$`).
   - Contact Phone: Valid 10-digit Indian phone number (`^[6-9]\d{9}$`).
   - Age Boundaries: Donor age (18 – 65 years); Patient age (1 – 90 years).
   - Medical Uploads: Validated file extension (`.pdf`, `.jpg`, `.jpeg`, `.png`) under 5MB.

---

## 6. Files to be Modified / Created

| File Path | Action | Description |
| :--- | :--- | :--- |
| [`lifelink/settings.py`](file:///c:/Users/Krish/OneDrive/Desktop/lifelink/lifelink/settings.py) | **Modify** | Add SQLite database fallback if local MySQL server is inactive. |
| `userapp/medical_matching.py` | **[NEW]** | Implement ABO compatibility matrix, MUCAI scoring model, and ischemia decay checks. |
| `userapp/ocr_service.py` | **[NEW]** | Implement real Tesseract OCR & PDF regex report parser for diagnostic extraction. |
| [`userapp/views.py`](file:///c:/Users/Krish/OneDrive/Desktop/lifelink/userapp/views.py) | **Modify** | Integrate medical matching engine & OCR parser into patient search & booking. |
| `management/commands/generate_medical_dataset.py` | **[NEW]** | Management command to generate 1,000+ synthetic patient & donor records for benchmark testing. |
| [`patientapp/views.py`](file:///c:/Users/Krish/OneDrive/Desktop/lifelink/patientapp/views.py) | **Modify** | Enforce medical validation and upload checks in patient requests. |
| [`hospitalapp/views.py`](file:///c:/Users/Krish/OneDrive/Desktop/lifelink/hospitalapp/views.py) | **Modify** | Add doctor verification workflow and allocation decision logging. |
| `templates/lifelink/patient.html` | **Modify** | Enhance match view with score breakdown, ABO compatibility flag, and ischemia window status. |

---

## 7. Testing and Documentation Plan

1. **Automated Unit & Integration Tests**:
   - Execute unit tests for ABO blood group matrix across all 64 donor-recipient combinations.
   - Run OCR parsing tests on sample medical laboratory PDF/Image reports.
   - Execute dataset generator (`generate_medical_dataset`) and measure query response time under 2,000+ synthetic records.
2. **Documentation & Presentation**:
   - Document the **MUCAI Allocation Model**, dataset benchmark results, and verification workflow.
   - Maintain clear labeling of the platform as an **Allocation Prototype & Simulation System**.

---
*Prepared for Faculty Review - LifeLink Development Team*
