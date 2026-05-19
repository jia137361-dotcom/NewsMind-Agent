from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import List, Dict, Optional
from services.advanced_ai_agent import (
    news_rag_service,
    news_analysis_agent,
    news_recommendation_agent
)
from config.db_database import get_db
from sqlalchemy.ext.asyncio import AsyncSession
from crud.news import get_news_list

router = APIRouter(prefix="/api/advanced-ai", tags=["Advanced AI Agent"])


class RAGAddDocumentsRequest(BaseModel):
    documents: List[str]


class RAGQueryRequest(BaseModel):
    question: str


class RAGResponse(BaseModel):
    answer: str
    status: str


class TrendAnalysisRequest(BaseModel):
    news_list: List[Dict[str, str]]


class TrendAnalysisResponse(BaseModel):
    analysis: str
    status: str


class EntityExtractionRequest(BaseModel):
    content: str


class EntityExtractionResponse(BaseModel):
    entities: str
    status: str


class TopicClassificationRequest(BaseModel):
    content: str


class TopicClassificationResponse(BaseModel):
    classification: str
    status: str


class PersonalizedRecommendationRequest(BaseModel):
    user_profile: Dict[str, str]
    limit: Optional[int] = 10


class PersonalizedRecommendationResponse(BaseModel):
    recommendations: str
    status: str


@router.post("/rag/add-documents", response_model=RAGResponse)
async def add_rag_documents(request: RAGAddDocumentsRequest):
    try:
        success = news_rag_service.add_documents(request.documents)
        if success:
            return RAGResponse(answer="文档添加成功", status="success")
        else:
            return RAGResponse(answer="文档添加失败", status="error")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/rag/query", response_model=RAGResponse)
async def rag_query(request: RAGQueryRequest):
    try:
        answer = news_rag_service.query(request.question)
        return RAGResponse(answer=answer, status="success")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/rag/clear-memory")
async def clear_rag_memory():
    try:
        news_rag_service.clear_memory()
        return {"status": "success", "message": "记忆已清除"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/analysis/trends", response_model=TrendAnalysisResponse)
async def analyze_trends(request: TrendAnalysisRequest):
    try:
        analysis = news_analysis_agent.analyze_trends(request.news_list)
        return TrendAnalysisResponse(analysis=analysis, status="success")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/analysis/entities", response_model=EntityExtractionResponse)
async def extract_entities(request: EntityExtractionRequest):
    try:
        entities = news_analysis_agent.extract_entities(request.content)
        return EntityExtractionResponse(entities=entities, status="success")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/analysis/classify", response_model=TopicClassificationResponse)
async def classify_topic(request: TopicClassificationRequest):
    try:
        classification = news_analysis_agent.classify_topic(request.content)
        return TopicClassificationResponse(classification=classification, status="success")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/recommendation/personalized", response_model=PersonalizedRecommendationResponse)
async def personalized_recommendation(request: PersonalizedRecommendationRequest, db: AsyncSession = Depends(get_db)):
    try:
        news_list_db = await get_news_list(db, skip=0, limit=request.limit)
        news_list = [{"title": news.title, "content": news.content} for news in news_list_db]
        recommendations = news_recommendation_agent.personalized_recommendation(request.user_profile, news_list)
        return PersonalizedRecommendationResponse(recommendations=recommendations, status="success")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/health")
async def health_check():
    return {"status": "healthy", "service": "Advanced AI Agent"}