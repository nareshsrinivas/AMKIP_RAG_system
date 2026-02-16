import google.generativeai as genai
from typing import List, Dict, Any, Optional
import httpx

from ..core.config import settings
from ..core.logging import logger


class RAGPipeline:
    """RAG pipeline for question answering"""
    
    def __init__(self):
        """Initialize RAG pipeline"""
        self.ollama_url = f"{settings.OLLAMA_BASE_URL}/api/generate"
        self.model = settings.OLLAMA_MODEL
        
        self.use_gemini = False
        if settings.GEMINI_API_KEY:
            try:
                genai.configure(api_key=settings.GEMINI_API_KEY)
                self.gemini_model = genai.GenerativeModel('gemini-flash-latest')
                self.use_gemini = True
                logger.info("Gemini API configured successfully")
            except Exception as e:
                logger.error(f"Failed to configure Gemini: {e}")
    
    async def generate_answer(
        self,
        question: str,
        context_documents: List[Dict[str, Any]]
    ) -> str:
        """
        Generate answer using retrieved context
        """
        try:
            # Build context from documents
            context = self._build_context(context_documents)
            
            # Create prompt
            prompt = self._create_prompt(question, context)
            
            if self.use_gemini:
                return await self._call_gemini(prompt)
            else:
                return await self._call_ollama(prompt)
            
        except Exception as e:
            logger.error(f"Error generating answer: {str(e)}")
            return "I encountered an error while generating the answer. Please try again."
    
    def _build_context(self, documents: List[Dict[str, Any]]) -> str:
        """Build context string from documents"""
        if not documents:
            return ""
            
        context_parts = []
        for idx, doc in enumerate(documents, 1):
            source_info = f"Source: {doc.get('source', 'Unknown')}"
            if doc.get('file_path'):
                source_info += f" - {doc['file_path']}"
            
            context_parts.append(
                f"[Document {idx}]\n"
                f"{source_info}\n"
                f"{doc['text']}\n"
            )
        
        return "\n\n".join(context_parts)
    
    def _create_prompt(self, question: str, context: str) -> str:
        """Create prompt for LLM"""
        if not context:
            # Prompt for when no documents are found (Greetings, General Knowledge)
            return f"""You are a helpful AI assistant for the AMKIP system.
            
            Question: {question}
            
            Instructions:
            1. If the user is greeting you (e.g., "Hi", "Hello"), respond politely and ask how you can help with their documents.
            2. If the user asks a general question, you may answer it using your general knowledge, but maintain a helpful and professional tone.
            3. If the question seems specific to a document but no context was provided, mention that you couldn't find relevant information in the uploaded documents.
            
            Answer:"""
            
        return f"""You are a helpful AI assistant that answers questions based on the provided context.

Context Information:
{context}

Question: {question}

Instructions:
1. Answer the question using ONLY information from the context above
2. If the context doesn't contain enough information, say so clearly
3. Cite which document(s) you used (e.g., "According to Document 1...")
4. Be concise and accurate
5. If you find code or technical details, explain them clearly

Answer:"""
    
    async def _call_gemini(self, prompt: str) -> str:
        """Call Gemini API"""
        try:
            # Run in executor to not block async loop
            response = await self.gemini_model.generate_content_async(prompt)
            return response.text
        except Exception as e:
            logger.error(f"Gemini API error: {e}")
            return "I'm having trouble connecting to Gemini. Please try again later."

    async def _call_ollama(self, prompt: str) -> str:
        """
        Call Ollama API for text generation
        """
        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(
                    self.ollama_url,
                    json={
                        "model": self.model,
                        "prompt": prompt,
                        "stream": False
                    }
                )
                
                if response.status_code == 200:
                    result = response.json()
                    return result.get("response", "No response generated")
                else:
                    logger.error(f"Ollama API error: {response.status_code}")
                    return self._fallback_answer(prompt)
                    
        except httpx.ConnectError:
            logger.warning("Could not connect to Ollama. Using fallback.")
            return self._fallback_answer(prompt)
        except Exception as e:
            logger.error(f"Error calling Ollama: {str(e)}")
            return self._fallback_answer(prompt)
    
    def _fallback_answer(self, prompt: str) -> str:
        """
        Fallback answer when LLM is not available
        """
        return (
            "I found relevant information but cannot generate a full answer at the moment. "
            "Please check the source documents provided for detailed information."
        )


# Global RAG pipeline instance
rag_pipeline = RAGPipeline()
