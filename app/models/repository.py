from pydantic import BaseModel, Field


class RepositoryConfig(BaseModel):
    owner: str = Field(..., min_length=1)
    repository: str = Field(..., min_length=1)
    github_token: str = Field(..., min_length=1)


class ReviewPRRequest(RepositoryConfig):
    pr_number: int = Field(..., gt=0)


class ConnectRepositoryResponse(BaseModel):
    success: bool
    repository: str
