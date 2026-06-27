from pydantic import BaseModel, Field, field_validator


class TextAnalysisRequest(BaseModel):
    text: str = Field(..., min_length=1)


class ParseDemoRequest(BaseModel):
    url: str = Field(..., min_length=1)


class CompetitorAnalysis(BaseModel):
    strengths: list[str]
    weaknesses: list[str]
    unique_offers: list[str]
    recommendations: list[str]
    summary: str


class ImageAnalysis(BaseModel):
    description: str
    marketing_insights: list[str]
    visual_style_score: float = Field(..., ge=0, le=10)
    visual_style_analysis: str
    recommendations: list[str]


class ArenaSide(BaseModel):
    score: float = Field(..., ge=0, le=10)
    pros: list[str]
    cons: list[str]


class ArenaCriterion(BaseModel):
    name: str
    a: str | int | float
    b: str | int | float
    winner: str  # "a" | "b" | "tie"

    @field_validator("a", "b", mode="before")
    @classmethod
    def _to_str(cls, v):
        return str(v)


class ArenaResult(BaseModel):
    company_a: ArenaSide
    company_b: ArenaSide
    criteria: list[ArenaCriterion]
    verdict: str


class DossierAnalysis(BaseModel):
    overall_score: float = Field(..., ge=0, le=10)
    strengths: list[str]
    weaknesses: list[str]
    unique_offers: list[str]
    recommendations: list[str]
    summary: str
