from web3 import Web3
import json
import os
from dotenv import load_dotenv  # ── NEW ──

# ── NEW ── this reads your .env file (a file that stays only on your
# own machine, never gets committed to git, and never gets zipped into
# your thesis submission) and loads its values into os.environ so the
# code below can read them.
load_dotenv()

w3 = Web3(Web3.HTTPProvider("http://127.0.0.1:7545"))


def load_abi(filename):
    with open(filename) as f:
        return json.load(f)


claims_abi = load_abi("contracts/claims_abi.json")
voting_abi = load_abi("contracts/voting_abi.json")
trustscore_abi = load_abi("contracts/trustscore_abi.json")
blacklist_abi = load_abi("contracts/blacklist_abi.json")

CLAIMS_ADDRESS = "0x7B4DD4fD37fd2fd1eA7A6AE7148F7431C5576C85"
VOTING_ADDRESS = "0xc3DfA0395D2F95909211A40652323aC2a21d56c1"
TRUSTSCORE_ADDRESS = "0x409AD68148b94A745D0E9178B38F517b79e716df"
BLACKLIST_ADDRESS = "0x854c6A2C1BB8A950C71690bb34A795b9741E5C2C"

claims_contract = w3.eth.contract(address=CLAIMS_ADDRESS, abi=claims_abi)
voting_contract = w3.eth.contract(address=VOTING_ADDRESS, abi=voting_abi)
trustscore_contract = w3.eth.contract(address=TRUSTSCORE_ADDRESS, abi=trustscore_abi)
blacklist_contract = w3.eth.contract(address=BLACKLIST_ADDRESS, abi=blacklist_abi)


# ── NEW ── small helper that reads a private key from the environment
# and fails LOUDLY and IMMEDIATELY at startup if it's missing, instead
# of failing confusingly later when someone tries to submit a claim.
def _require_env(var_name):
    value = os.environ.get(var_name)
    if not value:
        raise RuntimeError(
            f"Missing required environment variable: {var_name}. "
            f"Did you create a .env file? See .env.example for the format."
        )
    return value


# Demo accounts (Ganache)
# ── CHANGED ── addresses stay here (they're not secret — anyone can
# see them on the blockchain), but private_key now comes from .env
ACCOUNTS = {
    "claimant": {
        "address": "0xBDFC01f3312D438577af16B05b1a2DE6FD47D6dE",
        "private_key": _require_env("GANACHE_KEY_CLAIMANT"),
    },
    "investigator1": {
        "address": "0x7ffB4C23E9725a312c05310849387CcF17822261",
        "private_key": _require_env("GANACHE_KEY_INVESTIGATOR1"),
    },
    "investigator2": {
        "address": "0x3eA786EEEae76d5B3a8BcE98d805A12F265c0fB9",
        "private_key": _require_env("GANACHE_KEY_INVESTIGATOR2"),
    },
    "investigator3": {
        "address": "0xA0B3dd1a09c69835FCA58Fb579f92618d3172Fbb",
        "private_key": _require_env("GANACHE_KEY_INVESTIGATOR3"),
    },
}

STATUS_LABELS = {0: "Pending", 1: "Approved", 2: "Rejected", 3: "UnderReview"}


def _send_transaction(contract_function, sender_key_name):
    account = ACCOUNTS[sender_key_name]
    nonce = w3.eth.get_transaction_count(account["address"])
    txn = contract_function.build_transaction({
        "chainId": 1337,
        "gas": 300000,
        "gasPrice": w3.to_wei("20", "gwei"),
        "nonce": nonce,
    })
    signed = w3.eth.account.sign_transaction(txn, private_key=account["private_key"])
    tx_hash = w3.eth.send_raw_transaction(signed.raw_transaction)
    receipt = w3.eth.wait_for_transaction_receipt(tx_hash)
    return receipt.transactionHash.hex()


def submit_claim_to_blockchain(description, fraud_score, sender="claimant"):
    fn = claims_contract.functions.submitClaim(description, int(fraud_score))
    return _send_transaction(fn, sender)


def get_claim_from_blockchain(claim_id):
    claim = claims_contract.functions.getClaim(claim_id).call()
    return {
        "id": claim[0],
        "claimant": claim[1],
        "description": claim[2],
        "fraudScore": claim[3],
        "status": claim[4],
        "statusLabel": STATUS_LABELS.get(claim[4], "Unknown"),
        "timestamp": claim[5],
    }


def get_claim_count():
    return claims_contract.functions.claimCounter().call()


def get_all_claims():
    count = get_claim_count()
    return [get_claim_from_blockchain(i) for i in range(1, count + 1)]


def cast_vote_on_blockchain(claim_id, choice, sender):
    # choice: 1 = Approve, 2 = Reject
    fn = voting_contract.functions.castVote(int(claim_id), int(choice))
    return _send_transaction(fn, sender)


def get_vote_counts(claim_id):
    approve, reject, total, finalized = voting_contract.functions.getVoteCounts(int(claim_id)).call()
    return {"approve": approve, "reject": reject, "total": total, "finalized": finalized}


def get_trust_score(address):
    score, approved, rejected = trustscore_contract.functions.getScore(address).call()
    return {"score": score, "approvedCount": approved, "rejectedCount": rejected}


def is_blacklisted(address):
    return blacklist_contract.functions.isAddressBlacklisted(address).call()


def check_and_update_blacklist(address, sender="claimant"):
    fn = blacklist_contract.functions.checkAndUpdateBlacklist(address)
    return _send_transaction(fn, sender)

def record_trust_outcome(address, was_approved, sender="claimant"):
    fn = trustscore_contract.functions.recordOutcome(address, was_approved)
    return _send_transaction(fn, sender)
