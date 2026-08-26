# DefraudChain

**Blockchain Powered Vehicle Insurance Fraud Detection System Using Explainable Artificial Intelligence and Decentralised Trust Scoring**

Final Year Development Project BSc (Hons) Software Engineering
Student: Mohamed Nifal Muneer (st20286930 / CL/BSCSD/33/25)
Supervisor: Ms. Nimesha Amarasingha

The deployed web portal is branded **"Globalized Insurance Fraud Rating"** for the live system (`defraudchain.html`); "DefraudChain" remains the project's internal/academic name used throughout this documentation.

---

## 1. What this system does

DefraudChain automates and audits the vehicle insurance claims decision process by combining three layers:

1. **AI layer** a trained Gradient Boosting classifier scores every submitted claim's fraud probability (0-100%) and explains *why*, using SHAP (per claim feature attribution), not just a global importance score.
2. **Blockchain layer** four Solidity smart contracts (`Claims`, `Voting`, `TrustScore`, `Blacklist`) deployed on a local Ganache Ethereum network apply the decision logic and record every outcome immutably.
3. **Human in the loop layer** claims the AI cannot confidently decide (50-65% fraud probability) are escalated to a 3 investigator majority vote instead of being auto approved or auto rejected.

A claimant's **trust score** rises or falls automatically based on the outcome of every claim they file, and an automatic **blacklist** flags (and later un flags) any claimant whose trust score falls below a set threshold.

The system is exposed through a single, role based web portal (`defraudchain.html`) with three sign in tabs **Policyholder**, **Investigator**, and **Admin** all authenticating through one shared, token based login flow.

---

## 2. Decision logic

| AI fraud score | Outcome                                                    |
|----------------|------------------------------------------------------------|
| Below 50%      | Auto approved                                              |
| Above 65%      | Auto rejected                                              |
| 50%-65%        | Escalated to a 3 investigator vote (majority of 2 decides) |

| Vote/claim outcome | Trust score effect                                                     |
|---|------------------------------------------------------------------------|
| Approved | +5                                                                     |
| Rejected | -15                                                                    |
| Score falls below 20 | Claimant automatically blacklisted, blocked from filing further claims |
| Score recovers to 20+ | Claimant automatically un blacklisted                                  |

---

## 3. Architecture

```
┌─────────────────────────────────────────────────────────┐
│  Presentation Layer                                      │
│  defraudchain.html - Policyholder / Investigator / Admin  │
└───────────────────────┬───────────────────────────────────┘
                         │ HTTPS / JSON + Authorization: Bearer <JWT>
┌───────────────────────▼───────────────────────────────────┐
│  Application Layer (Flask, blueprint-per-domain)          │
│  Routes/auth_routes.py    routes/claims_routes.py         │
│  Routes/voting_routes.py  routes/admin_routes.py           │
│  Guarded by middleware.py (require_auth / require_role) │
│  Payloads checked by validation.py before reaching AI   │
└──────┬───────────────┬───────────────┬─────────────────────┘
       │               │               │
┌──────▼──────┐ ┌──────▼───────┐ ┌─────▼──────────┐
│ AI Service  │ │ Auth /Trust  │ │ Blockchain      │
│ (Gradient   │ │ Services     │ │ Service         │
│ Boosting +  │ │ (SQLite)     │ │ (Web3.py →      │
│ SHAP)       │ │              │ │ Ganache)         │
└─────────────┘ └──────────────┘ └──────┬───────────┘
                                          │ signs with keys
                                          │ loaded from .env
                          ┌───────────────▼───────────────┐
                          │ Ethereum (Ganache, Chain 1337) │
                          │ Claims · Voting · TrustScore ·  │
                          │ Blacklist smart contracts       │
                          └─────────────────────────────────┘
```

**Design pattern:** the Flask backend follows SOLID principles each `services/*.py` class has a single responsibility, routes depend on already-constructed service objects (`extensions.py`) rather than raw files/connections, and the AI layer is built behind a `BaseFraudModel` abstract interface so the underlying model can be replaced without touching route code.

---

## 4. Security architecture

Every protected API route is guarded in two layers before any business logic runs:

1. **Authentication (`middleware.py` / `services/auth_service.py`)** - `/auth/login` issues a signed JWT (username, role, 8 hour expiry) rather than the old unverified `{username, role}` object. `@require_auth` decodes and verifies this token on every protected route; a missing, expired, or tampered token is rejected with `401` before the route body executes.
2. **Access control (`middleware.py`)** - `@require_role(...)` restricts a route to specific roles (e.g. voting is investigator only, all `/api/admin/*` routes are admin only). `/api/my-claims/<username>` and `/api/my-status/<username>` additionally check the requester's verified identity matches the URL, so one user cannot view another's trust score by guessing a username. `/predict` uses the verified identity from the token not a client-supplied field to decide *whose* trust score an outcome affects.
3. **Input validation (`validation.py`)** - every field submitted to `/predict` is checked against the same allowed value lists the frontend dropdowns use, before the data reaches the AI model. This rejects malformed or malicious payloads with a clear `400` instead of letting them crash inside `LabelEncoder.transform()`.
4. **Secret management (`.env`, gitignored)** - the four Ganache private keys in `blockchain.py` are loaded from environment variables via `python-dotenv` rather than hardcoded in source. `.env.example` documents the required variable names with no real secrets. `.env` itself is excluded via `.gitignore` and must never be committed.

Passwords were already correctly hashed with Werkzeug's `generate_password_hash`/`check_password_hash` from an earlier session and required no change.

---

## 5. Project structure

```
project/
├── app.py                        # Flask application factory
├── config.py                     # All configuration/paths in one place
├── extensions.py                 # Shared service instances
├── blockchain.py                 # Web3.py bridge to the smart contracts (keys from .env)
├── middleware.py                 # require_auth / require_role guards
├── validation.py                 # Server-side claim field validation
├── .env                          # Real secrets — NEVER commit (gitignored)
├── .env.example                  # Safe template of required variable names
├── services/
│   ├── ai_service.py             # Model loading, prediction, SHAP explanation
│   ├── auth_service.py           # Registration, login, JWT issuance
│   ├── trust_service.py          # Personal trust score / blacklist tracking
│   ├── claim_store_service.py    # Off-chain claim evidence storage
│   └── model_registry_service.py # Exposes all 5 trained models' results
├── routes/
│   ├── auth_routes.py            # Public: register, login
│   ├── claims_routes.py          # Auth required; self-or-admin on per-user routes
│   ├── voting_routes.py          # Auth + investigator role required
│   └── admin_routes.py           # Auth + admin role required
├── contracts/
│   ├── claims_abi.json / voting_abi.json / trustscore_abi.json / blacklist_abi.json
├── ml_model/
│   ├── fraud_model.pkl / label_encoders.pkl / scaler.pkl / feature_columns.pkl
│   ├── model_comparison.json     # Evaluation metrics for all 5 trained models
│   └── dropdown_options.json     # Canonical field options shared with the frontend
├── defraudchain.html             # Unified frontend (Policyholder/Investigator/Admin)
├── claim_details_store.json      # Off-chain claim evidence (auto generated, gitignored)
├── defraudchain_users.db         # SQLite user accounts (auto-generated, gitignored)
└── requirements.txt
```

---

## 6. Machine learning

Trained and compared on the Kaggle vehicle insurance fraud dataset (15,420 rows, -6% fraud, class balanced with SMOTE):

| Model | Accuracy | Precision | Recall | F1 |
|---|---|---|---|---|
| Random Forest | 0.9056 | 0.1688 | 0.1459 | 0.1565 |
| Logistic Regression | 0.7737 | 0.1392 | 0.5351 | 0.2210 |
| Decision Tree | 0.8570 | 0.1559 | 0.3135 | 0.2083 |
| **Gradient Boosting (selected)** | 0.8213 | 0.1624 | 0.4757 | **0.2421** |
| Neural Network | 0.8706 | 0.1614 | 0.2757 | 0.2036 |

**Gradient Boosting was selected on F1 score, not accuracy** on this imbalanced dataset, a model that mostly predicts "legitimate" (like Random Forest here) scores high on accuracy while catching very little real fraud. All five models' results are available live from the running system at `GET /api/model-comparison`, not only in the training notebook.

Per claim explainability is provided by **SHAP** (`shap.TreeExplainer`), showing exactly which submitted fields pushed *that specific claim* toward fraud or legitimate visible to Investigators and Admin.

---

## 7. Smart contracts

| Contract | Responsibility                                                                      |
|---|-------------------------------------------------------------------------------------|
| `Claims.sol` | Stores claims, applies the auto approve/ auto reject/ escalate threshold logic      |
| `Voting.sol` | Lets 3 investigator accounts vote on escalated claims, finalises on a majority of 2 |
| `TrustScore.sol` | Adjusts a claimant's on chain trust score (+5/−15) based on claim outcomes          |
| `Blacklist.sol` | Auto flags/ un flags an address based on its current trust score                    |

All four are deployed to a local Ganache network. `Voting` calls back into `Claims` and `TrustScore` automatically, in the same transaction, once a majority vote is reached.

---

## 8. Setup & running the system

### Prerequisites
- Python 3.10+
- [Ganache](https://trufflesuite.com/ganache/) (desktop app)
- A modern browser

### First-time setup
```bash
pip install -r requirements.txt
```

Copy `.env.example` to `.env` and fill in your real Ganache private keys and a random `JWT_SECRET`:
```bash
cp .env.example .env
```
`.env` is gitignored never commit it or share its contents.

### Every time you use the system
1. **Open Ganache** select your saved, named workspace (never "Quickstart", which resets on every restart)
2. **Start the backend:**
   ```bash
   python app.py
   ```
   You should see:
   ```
   ✅ AI service ready (Gradient Boosting + SHAP explainer)
   ✅ All services initialised
   ✅ DefraudChain backend starting...
    * Running on http://127.0.0.1:5000
   ```
3. **Open `defraudchain.html`** in your browser

### Default accounts
| Username | Role | Password |
|---|---|---|
| `Investigator1` / `Investigator2` / `Investigator3` | Investigator | `defraud123` |
| `admin` | Admin | `defraud123` |

Claimants register their own accounts via the portal.

---

## 9. API reference

| Method | Route | Auth required |
|---|---|---|
| POST | `/auth/register` | Public |
| POST | `/auth/login` | Public |
| POST | `/predict` | Logged in (any role) |
| GET | `/api/claims` | Logged in (any role) |
| GET | `/api/claims/<id>` | Logged in (any role) |
| GET | `/api/claims/<id>/details` | Logged in (any role) |
| GET | `/api/my-claims/<username>` | Logged in, self or admin |
| GET | `/api/my-status/<username>` | Logged in, self or admin |
| POST | `/api/vote` | Investigator |
| GET | `/api/trust-score/<address>` | Admin |
| GET | `/api/blacklist/<address>` | Admin |
| POST | `/api/blacklist/check` | Admin |
| GET | `/api/admin/blacklisted-clients` | Admin |
| GET | `/api/model-comparison` | Public |

Protected routes require an `Authorization: Bearer <token>` header, using the token returned by `/auth/login`.

---

## 10. Known limitations

- All registered claimants currently transact through a single shared blockchain wallet rather than individually provisioned ones a scoped trade-off for this proof-of-concept, not a production design.
- The system runs on a local Ganache network, not a public or consortium Ethereum chain.
- JWTs are not currently refreshable  a session simply expires after 8 hours and the user must log in again.

## 11. Future work

- Individual blockchain wallet per registered claimant
- Refresh-token flow for longer lived sessions without re-entering credentials
- Public/consortium network deployment
- Self-learning retraining pipeline using confirmed investigator vote outcomes as new labelled data

---

## 12. Tech stack

Python · Flask · PyJWT · python-dotenv · scikit-learn · SHAP · TensorFlow/Keras (comparison model) · Solidity · Remix IDE · Ganache · Web3.py · SQLite · HTML/CSS/JavaScript
