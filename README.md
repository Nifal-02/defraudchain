# DefraudChain

**Blockchain-Powered Vehicle Insurance Fraud Detection System Using Explainable Artificial Intelligence and Decentralised Trust Scoring**

Final Year Development Project — BSc (Hons) Software Engineering
Student: Mohamed Nifal Muneer (st20286930 / CL/BSCSD/33/25)
Supervisor: Ms. Nimesha Amarasingha

---

## 1. What this system does

DefraudChain automates and audits the vehicle insurance claims decision process by combining three layers:

1. **AI layer** — a trained Gradient Boosting classifier scores every submitted claim's fraud probability (0–100%) and explains *why*, using SHAP (per-claim feature attribution), not just a global importance score.
2. **Blockchain layer** — four Solidity smart contracts (`Claims`, `Voting`, `TrustScore`, `Blacklist`) deployed on a local Ganache Ethereum network apply the decision logic and record every outcome immutably.
3. **Human-in-the-loop layer** — claims the AI cannot confidently decide (50–65% fraud probability) are escalated to a 3-investigator majority vote instead of being auto-approved or auto-rejected.

A claimant's **trust score** rises or falls automatically based on the outcome of every claim they file, and an automatic **blacklist** flags (and later un-flags) any claimant whose trust score falls below a set threshold.

The system is exposed through a single, role-based web portal (`vifds_portal.html`) with three views: **Claimant**, **Investigator**, and **Admin**.

---

## 2. Decision logic

| AI fraud score | Outcome |
|---|---|
| Below 50% | Auto-approved |
| Above 65% | Auto-rejected |
| 50%–65% | Escalated to a 3-investigator vote (majority of 2 decides) |

| Vote/claim outcome | Trust score effect |
|---|---|
| Approved | +5 |
| Rejected | −15 |
| Score falls below 20 | Claimant automatically blacklisted, blocked from filing further claims |
| Score recovers to 20+ | Claimant automatically un-blacklisted |

---

## 3. Architecture

```
┌─────────────────────────────────────────────────────────┐
│  Presentation Layer                                      │
│  vifds_portal.html — Claimant / Investigator / Admin      │
└───────────────────────┬───────────────────────────────────┘
                         │ HTTPS / JSON
┌───────────────────────▼───────────────────────────────────┐
│  Application Layer (Flask, blueprint-per-domain)          │
│  routes/auth_routes.py    routes/claims_routes.py         │
│  routes/voting_routes.py  routes/admin_routes.py           │
└──────┬───────────────┬───────────────┬─────────────────────┘
       │               │               │
┌──────▼──────┐ ┌──────▼───────┐ ┌─────▼──────────┐
│ AI Service  │ │ Auth /Trust  │ │ Blockchain      │
│ (Gradient   │ │ Services     │ │ Service         │
│ Boosting +  │ │ (SQLite)     │ │ (Web3.py →      │
│ SHAP)       │ │              │ │ Ganache)         │
└─────────────┘ └──────────────┘ └──────┬───────────┘
                                          │
                          ┌───────────────▼───────────────┐
                          │ Ethereum (Ganache, Chain 1337) │
                          │ Claims · Voting · TrustScore ·  │
                          │ Blacklist smart contracts       │
                          └─────────────────────────────────┘
```

**Design pattern:** the Flask backend follows SOLID principles — each `services/*.py` class has a single responsibility, routes depend on already-constructed service objects (`extensions.py`) rather than raw files/connections, and the AI layer is built behind a `BaseFraudModel` abstract interface so the underlying model can be replaced without touching route code.

---

## 4. Project structure

```
project/
├── app.py                        # Flask application factory
├── config.py                     # All configuration/paths in one place
├── extensions.py                 # Shared service instances
├── blockchain.py                 # Web3.py bridge to the smart contracts
├── services/
│   ├── ai_service.py             # Model loading, prediction, SHAP explanation
│   ├── auth_service.py           # Registration & login
│   ├── trust_service.py          # Personal trust score / blacklist tracking
│   ├── claim_store_service.py    # Off-chain claim evidence storage
│   └── model_registry_service.py # Exposes all 5 trained models' results
├── routes/
│   ├── auth_routes.py
│   ├── claims_routes.py
│   ├── voting_routes.py
│   └── admin_routes.py
├── contracts/
│   ├── Claims.sol
│   ├── Voting.sol
│   ├── TrustScore.sol
│   └── Blacklist.sol
├── vifds_portal.html             # Unified frontend (Claimant/Investigator/Admin)
├── VehicleClaimFraudDetection.ipynb  # Model training & comparison notebook
├── fraud_model.pkl / label_encoders.pkl / scaler.pkl / feature_columns.pkl
├── model_comparison.json         # Evaluation metrics for all 5 trained models
├── claim_details_store.json      # Off-chain claim evidence (auto-generated)
├── defraudchain_users.db         # SQLite user accounts (auto-generated)
└── requirements.txt
```

---

## 5. Machine learning

Trained and compared on the Kaggle vehicle insurance fraud dataset (15,420 rows, ~6% fraud, class-balanced with SMOTE):

| Model | Accuracy | Precision | Recall | F1 |
|---|---|---|---|---|
| Random Forest | 0.9056 | 0.1688 | 0.1459 | 0.1565 |
| Logistic Regression | 0.7737 | 0.1392 | 0.5351 | 0.2210 |
| Decision Tree | 0.8570 | 0.1559 | 0.3135 | 0.2083 |
| **Gradient Boosting (selected)** | 0.8213 | 0.1624 | 0.4757 | **0.2421** |
| Neural Network | 0.8706 | 0.1614 | 0.2757 | 0.2036 |

**Gradient Boosting was selected on F1-score, not accuracy** — on this imbalanced dataset, a model that mostly predicts "legitimate" (like Random Forest here) scores high on accuracy while catching very little real fraud. All five models' results are available live from the running system at `GET /api/model-comparison`, not only in the training notebook.

Per-claim explainability is provided by **SHAP** (`shap.TreeExplainer`), showing exactly which submitted fields pushed *that specific claim* toward fraud or legitimate — visible to Investigators and Admin.

---

## 6. Smart contracts

| Contract | Responsibility |
|---|---|
| `Claims.sol` | Stores claims; applies the auto-approve/auto-reject/escalate threshold logic |
| `Voting.sol` | Lets 3 investigator accounts vote on escalated claims; finalises on a majority of 2 |
| `TrustScore.sol` | Adjusts a claimant's on-chain trust score (+5/−15) based on claim outcomes |
| `Blacklist.sol` | Auto-flags/un-flags an address based on its current trust score |

All four are deployed to a local Ganache network. `Voting` calls back into `Claims` and `TrustScore` automatically, in the same transaction, once a majority vote is reached.

---

## 7. Setup & running the system

### Prerequisites
- Python 3.10+
- [Ganache](https://trufflesuite.com/ganache/) (desktop app)
- A modern browser

### First-time setup
```bash
pip install -r requirements.txt
```

### Every time you use the system
1. **Open Ganache** — select your saved, named workspace (never "Quickstart", which resets on every restart)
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
3. **Open `vifds_portal.html`** in your browser

### Default accounts
| Username | Role | Password |
|---|---|---|
| `Investigator1` / `Investigator2` / `Investigator3` | Investigator | `defraud123` |
| `admin` | Admin | `defraud123` |

Claimants register their own accounts via the portal.

---

## 8. API reference

| Method | Route | Purpose |
|---|---|---|
| POST | `/auth/register` | Create a claimant account |
| POST | `/auth/login` | Log in |
| POST | `/predict` | Score a claim with AI, write it to the blockchain |
| GET | `/api/claims` | List all claims |
| GET | `/api/claims/<id>` | Get one claim + its vote counts |
| GET | `/api/claims/<id>/details` | Get a claim's SHAP explanation + submitted fields |
| GET | `/api/my-claims/<username>` | A claimant's own claim history |
| GET | `/api/my-status/<username>` | A claimant's personal trust score |
| POST | `/api/vote` | Cast an investigator vote |
| GET | `/api/trust-score/<address>` | On-chain trust score for an address |
| GET | `/api/blacklist/<address>` | Blacklist status for an address |
| POST | `/api/blacklist/check` | Force a blacklist re-check |
| GET | `/api/admin/blacklisted-clients` | Admin: full blacklist report with identities |
| GET | `/api/model-comparison` | Evaluation results for all 5 trained models |

---

## 9. Known limitations

- All registered claimants currently transact through a single shared blockchain wallet rather than individually provisioned ones — a scoped trade-off for this proof-of-concept, not a production design.
- Private keys are stored in `blockchain.py` rather than a secure key-management service.
- Role enforcement currently relies on the client-side login flow; API routes do not yet independently verify the caller's session/role server-side. This is documented as a priority item for hardening before any production deployment.
- The system runs on a local Ganache network, not a public or consortium Ethereum chain.

## 10. Future work

- Individual blockchain wallet per registered claimant
- Server-side session/token-based authentication and per-route role enforcement
- Secure secrets management (environment-based or vault-based key storage)
- Public/consortium network deployment
- Self-learning retraining pipeline using confirmed investigator vote outcomes as new labelled data

---

## 11. Tech stack

Python · Flask · scikit-learn · SHAP · TensorFlow/Keras (comparison model) · Solidity · Remix IDE · Ganache · Web3.py · SQLite · HTML/CSS/JavaScript
