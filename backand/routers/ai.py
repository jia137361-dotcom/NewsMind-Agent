from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import List, Dict, Optional
from services.ai_agent import ai_agent
from config.db_database import get_db
from sqlalchemy.ext.asyncio import AsyncSession
from crud.news import get_news_list

router = APIRouter(prefix="/api/ai", tags=["AI Agent"])


class ChatRequest(BaseModel):
    messages: List[Dict[str, str]]


class ChatResponse(BaseModel):
    response: str
    status: str


class NewsSummaryRequest(BaseModel):
    content: str


class NewsSummaryResponse(BaseModel):
    summary: str
    status: str


class SentimentAnalysisRequest(BaseModel):
    content: str


class SentimentAnalysisResponse(BaseModel):
    sentiment: str
    reason: str
    status: str


class TitleGenerationRequest(BaseModel):
    content: str


class TitleGenerationResponse(BaseModel):
    title: str
    status: str


class NewsQARequest(BaseModel):
    content: str
    question: str


class NewsQAResponse(BaseModel):
    answer: str
    status: str


class NewsRecommendRequest(BaseModel):
    current_news: str
    limit: Optional[int] = 5


class NewsRecommendResponse(BaseModel):
    recommendations: List[str]
    status: str


class NewsReportRequest(BaseModel):
    news_list: List[Dict[str, str]]


class NewsReportResponse(BaseModel):
    report: str
    status: str


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    try:
        response = await ai_agent.chat_completion(request.messages)
        return ChatResponse(response=response, status="success")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/summarize", response_model=NewsSummaryResponse)
async def summarize_news(request: NewsSummaryRequest):
    try:
        summary = await ai_agent.summarize_news(request.content)
        return NewsSummaryResponse(summary=summary, status="success")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/sentiment", response_model=SentimentAnalysisResponse)
async def analyze_sentiment(request: SentimentAnalysisRequest):
    try:
        result = await ai_agent.analyze_news_sentiment(request.content)
        parts = result.split("：") if "：" in result else result.split(":")
        sentiment = parts[0].strip() if len(parts) > 1 else "中性"
        reason = parts[1].strip() if len(parts) > 1 else result
        return SentimentAnalysisResponse(sentiment=sentiment, reason=reason, status="success")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/generate-title", response_model=TitleGenerationResponse)
async def generate_title(request: TitleGenerationRequest):
    try:
        title = await ai_agent.generate_news_title(request.content)
        return TitleGenerationResponse(title=title, status="success")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/qa", response_model=NewsQAResponse)
async def news_qa(request: NewsQARequest):
    try:
        answer = await ai_agent.answer_news_question(request.content, request.question)
        return NewsQAResponse(answer=answer, status="success")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/recommend", response_model=NewsRecommendResponse)
async def recommend_news(request: NewsRecommendRequest, db: AsyncSession = Depends(get_db)):
    try:
        news_list_db = await get_news_list(db, skip=0, limit=request.limit)
        news_titles = [news.title for news in news_list_db]
        result = await ai_agent.recommend_related_news(request.current_news, news_titles)
        recommendations = [r.strip() for r in result.split("\n") if r.strip()]
        return NewsRecommendResponse(recommendations=recommendations, status="success")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/report", response_model=NewsReportResponse)
async def generate_report(request: NewsReportRequest):
    try:
        report = await ai_agent.generate_report(request.news_list)
        return NewsReportResponse(report=report, status="success")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/health")
async def health_check():
    return {"status": "healthy", "service": "AI Agent"}