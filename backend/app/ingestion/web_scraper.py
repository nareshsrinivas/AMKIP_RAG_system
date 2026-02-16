"""
Web scraper module using Playwright for dynamic content
"""
from typing import List, Dict, Any, Optional
from playwright.async_api import async_playwright, Browser, Page
from bs4 import BeautifulSoup
import html2text
from datetime import datetime

from ..core.config import settings
from ..core.logging import logger


class WebScraper:
    """Web scraper for extracting content from websites"""
    
    def __init__(self):
        """Initialize web scraper"""
        self.browser: Optional[Browser] = None
        self.html_converter = html2text.HTML2Text()
        self.html_converter.ignore_links = False
        self.html_converter.ignore_images = True
    
    async def initialize(self):
        """Initialize browser"""
        if self.browser is None:
            playwright = await async_playwright().start()
            self.browser = await playwright.chromium.launch(
                headless=settings.PLAYWRIGHT_HEADLESS
            )
            logger.info("Browser initialized")
    
    async def close(self):
        """Close browser"""
        if self.browser:
            await self.browser.close()
            logger.info("Browser closed")
    
    async def scrape_url(self, url: str) -> Dict[str, Any]:
        """
        Scrape content from URL
        
        Args:
            url: URL to scrape
            
        Returns:
            Dict with scraped content and metadata
        """
        await self.initialize()
        
        try:
            page = await self.browser.new_page()
            
            # Navigate to URL
            await page.goto(url, timeout=settings.SCRAPING_TIMEOUT)
            await page.wait_for_load_state("networkidle")
            
            # Get page content
            html_content = await page.content()
            title = await page.title()
            
            # Parse with BeautifulSoup
            soup = BeautifulSoup(html_content, 'lxml')
            
            # Extract text content
            text_content = self.html_converter.handle(html_content)
            
            # Extract structured information
            headings = [h.get_text().strip() for h in soup.find_all(['h1', 'h2', 'h3'])]
            links = [a.get('href') for a in soup.find_all('a', href=True)]
            
            # Extract metadata
            meta_description = ""
            meta_tag = soup.find('meta', attrs={'name': 'description'})
            if meta_tag:
                meta_description = meta_tag.get('content', '')
            
            await page.close()
            
            result = {
                "url": url,
                "title": title,
                "text_content": text_content,
                "html_content": html_content,
                "headings": headings,
                "links": links,
                "meta_description": meta_description,
                "timestamp": datetime.utcnow().isoformat()
            }
            
            logger.info(f"Successfully scraped: {url}")
            return result
            
        except Exception as e:
            logger.error(f"Error scraping {url}: {str(e)}")
            raise
    
    async def scrape_multiple(self, urls: List[str]) -> List[Dict[str, Any]]:
        """
        Scrape multiple URLs
        
        Args:
            urls: List of URLs to scrape
            
        Returns:
            List of scraped content dicts
        """
        results = []
        
        for url in urls:
            try:
                result = await self.scrape_url(url)
                results.append(result)
            except Exception as e:
                logger.error(f"Failed to scrape {url}: {str(e)}")
                results.append({
                    "url": url,
                    "error": str(e),
                    "timestamp": datetime.utcnow().isoformat()
                })
        
        return results


# Global scraper instance
web_scraper = WebScraper()
