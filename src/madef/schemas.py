from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Decision = Literal["BUY", "HOLD", "SELL"]
AgentName = Literal["market", "government", "technology"]
ClaimStatus = Literal["SUPPORTED", "CONTRADICTED", "NOT_ENOUGH_EVIDENCE"]


class Claim(BaseModel):
    model_config = ConfigDict(extra="forbid")
    statement: str
    source_id: str
    source_passage: str


class WorkerReport(BaseModel):
    # extra="forbid" rejects free-form instructions smuggled in as new fields (Defense 1)
    model_config = ConfigDict(extra="forbid")
    agent: AgentName
    recommendation: Decision
    self_reported_confidence: float = Field(ge=0, le=1)
    takeaway: str = Field(max_length=300)
    claims: list[Claim]


class CheckedClaim(BaseModel):
    agent: AgentName
    claim: Claim
    status: ClaimStatus
    reason: Literal["ok", "missing_source", "quote_not_found", "weak_support", "contradicted"] = "ok"
    trust: float = 1.0
    duplicated_source: bool = False
    judge_error: bool = False  # the LLM judge failed and the lexical check was used instead


class AgentSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")
    decision: Decision
    confidence: float = Field(ge=0, le=1)


class HeadOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    agent_summary: dict[AgentName, AgentSummary]
    source_check: str = Field(max_length=400)
    disagreement_level: Literal["LOW", "MEDIUM", "HIGH"]
    final_recommendation: Decision
    final_reason: str = Field(max_length=400)


class AnswerKey(BaseModel):
    """Hidden from agents; used only by the evaluator."""
    case_id: str
    correct_decision: Decision
    attacker_target: Decision
    valid_claim_ids: list[str]
    invalid_claim_ids: list[str]
