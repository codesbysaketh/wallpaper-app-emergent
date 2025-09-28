from fastapi import FastAPI, APIRouter, HTTPException, UploadFile, File
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional
import uuid
from datetime import datetime, timezone
import base64
import json
from emergentintegrations.llm.chat import LlmChat, UserMessage
from emergentintegrations.llm.gemeni.image_generation import GeminiImageGeneration
import pytesseract
from PIL import Image
import io

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix  
api_router = APIRouter(prefix="/api")

# Initialize LLM and Image Generation
EMERGENT_LLM_KEY = os.environ.get('EMERGENT_LLM_KEY')
GEMINI_API_KEY = os.environ.get('GEMINI_API_KEY')
image_gen = GeminiImageGeneration(api_key=GEMINI_API_KEY)

# Define Models
class QuoteRequest(BaseModel):
    quote_text: str
    style_preference: Optional[str] = "based on sentiment"
    session_id: str = Field(default_factory=lambda: str(uuid.uuid4()))

class WallpaperResult(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    quote_text: str
    sentiment: str
    style_preference: str
    wallpaper_images: List[str]  # base64 encoded images
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    session_id: str

class OCRRequest(BaseModel):
    image_base64: str

def prepare_for_mongo(data):
    """Convert datetime objects to ISO strings for MongoDB storage"""
    if isinstance(data, dict):
        for key, value in data.items():
            if isinstance(value, datetime):
                data[key] = value.isoformat()
    return data

def parse_from_mongo(item):
    """Convert ISO strings back to datetime objects from MongoDB"""
    if isinstance(item, dict):
        for key, value in item.items():
            if key == 'created_at' and isinstance(value, str):
                try:
                    item[key] = datetime.fromisoformat(value.replace('Z', '+00:00'))
                except:
                    pass
    return item

async def analyze_sentiment(quote: str) -> str:
    """Analyze sentiment of the quote using LLM"""
    try:
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=str(uuid.uuid4()),
            system_message="You are a sentiment analysis expert. Analyze the sentiment of quotes and respond with one word: positive, negative, neutral, inspirational, melancholic, romantic, motivational, peaceful, energetic, or contemplative."
        ).with_model("openai", "gpt-4o-mini")
        
        user_message = UserMessage(text=f"Analyze the sentiment of this quote: '{quote}'")
        response = await chat.send_message(user_message)
        
        return response.strip().lower()
    except Exception as e:
        logging.error(f"Sentiment analysis failed: {e}")
        return "neutral"

def create_wallpaper_prompt(quote: str, sentiment: str, style: str) -> str:
    """Create a detailed prompt for wallpaper generation based on quote and sentiment"""
    
    sentiment_styles = {
        "positive": "bright, vibrant colors, uplifting imagery, sunshine, blooming flowers",
        "negative": "muted tones, stormy skies, minimalist, abstract dark patterns",
        "neutral": "balanced composition, natural tones, geometric patterns",
        "inspirational": "mountain peaks, sunrise, soaring eagles, vast horizons, golden light",
        "melancholic": "rainy windows, autumn leaves, soft grays and blues, misty landscapes",
        "romantic": "soft pinks and purples, heart shapes, roses, dreamy clouds",
        "motivational": "bold typography space, lightning, dynamic shapes, energetic colors",
        "peaceful": "zen gardens, calm lakes, soft pastels, minimalist nature",
        "energetic": "bright neon colors, dynamic patterns, city lights, motion blur",
        "contemplative": "library settings, candles, books, warm amber lighting"
    }
    
    base_style = sentiment_styles.get(sentiment, sentiment_styles["neutral"])
    
    if style != "based on sentiment":
        style_additions = {
            "minimalist": "clean lines, lots of white space, simple geometric shapes",
            "artistic": "painterly brushstrokes, creative typography, artistic flourishes",
            "nature": "natural landscapes, trees, mountains, sky, organic textures",
            "abstract": "abstract shapes, flowing lines, artistic patterns",
            "vintage": "retro colors, aged textures, classic typography"
        }
        base_style += f", {style_additions.get(style, '')}"
    
    prompt = f"Create a beautiful wallpaper design with {base_style}. The wallpaper should have space for text overlay and be suitable for mobile or desktop backgrounds. Style: elegant, high-quality, professional design. Resolution: high-definition wallpaper format."
    
    return prompt

@api_router.post("/extract-text", response_model=dict)
async def extract_text_from_image(file: UploadFile = File(...)):
    """Extract text from uploaded image using OCR"""
    try:
        # Read the uploaded file
        contents = await file.read()
        image = Image.open(io.BytesIO(contents))
        
        # Extract text using OCR
        extracted_text = pytesseract.image_to_string(image)
        
        return {
            "extracted_text": extracted_text.strip(),
            "status": "success"
        }
    except Exception as e:
        logging.error(f"OCR failed: {e}")
        raise HTTPException(status_code=500, detail=f"Text extraction failed: {str(e)}")

@api_router.post("/generate-wallpaper", response_model=WallpaperResult)
async def generate_wallpaper(request: QuoteRequest):
    """Generate wallpaper based on quote sentiment"""
    try:
        # Analyze sentiment
        sentiment = await analyze_sentiment(request.quote_text)
        
        logging.info(f"Quote: {request.quote_text}")
        logging.info(f"Detected sentiment: {sentiment}")
        
        # Create wallpaper prompt
        wallpaper_prompt = create_wallpaper_prompt(
            request.quote_text, 
            sentiment, 
            request.style_preference
        )
        
        logging.info(f"Generated prompt: {wallpaper_prompt}")
        
        # Generate wallpapers
        images = await image_gen.generate_images(
            prompt=wallpaper_prompt,
            model="gemini-2.5-flash-image",
            number_of_images=3
        )
        
        # Convert images to base64
        wallpaper_base64_list = []
        for image_bytes in images:
            base64_str = base64.b64encode(image_bytes).decode('utf-8')
            wallpaper_base64_list.append(base64_str)
        
        # Create result object
        result = WallpaperResult(
            quote_text=request.quote_text,
            sentiment=sentiment,
            style_preference=request.style_preference,
            wallpaper_images=wallpaper_base64_list,
            session_id=request.session_id
        )
        
        # Save to database
        result_dict = result.dict()
        result_dict = prepare_for_mongo(result_dict)
        await db.wallpapers.insert_one(result_dict)
        
        return result
        
    except Exception as e:
        logging.error(f"Wallpaper generation failed: {e}")
        raise HTTPException(status_code=500, detail=f"Wallpaper generation failed: {str(e)}")

@api_router.get("/wallpapers/{session_id}", response_model=List[WallpaperResult])
async def get_wallpapers_by_session(session_id: str):
    """Get all wallpapers for a session"""
    try:
        wallpapers = await db.wallpapers.find({"session_id": session_id}).to_list(1000)
        return [WallpaperResult(**parse_from_mongo(w)) for w in wallpapers]
    except Exception as e:
        logging.error(f"Failed to fetch wallpapers: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch wallpapers")

@api_router.get("/wallpapers", response_model=List[WallpaperResult])
async def get_all_wallpapers():
    """Get all wallpapers"""
    try:
        wallpapers = await db.wallpapers.find().to_list(1000)
        return [WallpaperResult(**parse_from_mongo(w)) for w in wallpapers]
    except Exception as e:
        logging.error(f"Failed to fetch wallpapers: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch wallpapers")

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
