from fastapi import FastAPI, APIRouter, HTTPException, Header, Response, Request
from fastapi.responses import JSONResponse
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional
import uuid
from datetime import datetime, timezone, timedelta
from passlib.context import CryptContext
import jwt
import httpx
import random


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

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# JWT settings
SECRET_KEY = os.environ.get("SECRET_KEY", "your-secret-key-change-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_DAYS = 7


# Models
class User(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    email: str
    name: str
    password_hash: Optional[str] = None
    picture: Optional[str] = None
    auth_type: str  # "jwt", "google", "demo"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class UserSession(BaseModel):
    user_id: str
    session_token: str
    expires_at: datetime
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class Account(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    account_type: str  # "paypal" or "bitcoin"
    balance: float
    currency: str  # "USD" or "BTC"
    account_number: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class Transaction(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    from_account: str
    to_account: str
    amount: float
    currency: str
    transaction_type: str  # "send", "receive", "exchange"
    status: str = "completed"
    description: Optional[str] = None
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


# Request/Response Models
class RegisterRequest(BaseModel):
    email: str
    password: str
    name: str


class LoginRequest(BaseModel):
    email: str
    password: str


class AuthResponse(BaseModel):
    user: dict
    session_token: str


class SendMoneyRequest(BaseModel):
    from_account_id: str
    to_account_id: str
    amount: float
    description: Optional[str] = None


class GameState(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    coins: float = 0.0
    total_clicks: int = 0
    total_coins_earned: float = 0.0
    click_value: float = 1.0
    coins_per_second: float = 0.0
    upgrades: dict = Field(default_factory=dict)
    achievements: List[str] = Field(default_factory=list)
    daily_streak: int = 0
    last_daily_claim: Optional[datetime] = None
    last_active: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class UpgradeRequest(BaseModel):
    upgrade_id: str


# Helper functions
def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def create_session_token(user_id: str) -> str:
    expires = datetime.now(timezone.utc) + timedelta(days=ACCESS_TOKEN_EXPIRE_DAYS)
    token_data = {"user_id": user_id, "exp": expires}
    return jwt.encode(token_data, SECRET_KEY, algorithm=ALGORITHM)


async def get_current_user(authorization: Optional[str] = None, request: Request = None):
    # Check cookie first
    session_token = None
    if request:
        session_token = request.cookies.get("session_token")
    
    # Fallback to Authorization header
    if not session_token and authorization:
        session_token = authorization.replace("Bearer ", "")
    
    if not session_token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    # Check in database
    session = await db.user_sessions.find_one({"session_token": session_token})
    if not session:
        raise HTTPException(status_code=401, detail="Invalid session")
    
    # Check expiration
    expires_at = session["expires_at"]
    if isinstance(expires_at, str):
        expires_at = datetime.fromisoformat(expires_at.replace('Z', '+00:00'))
    elif not expires_at.tzinfo:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at < datetime.now(timezone.utc):
        await db.user_sessions.delete_one({"session_token": session_token})
        raise HTTPException(status_code=401, detail="Session expired")
    
    # Get user
    user = await db.users.find_one({"id": session["user_id"]})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    user.pop("password_hash", None)
    user.pop("_id", None)
    return user


async def create_default_accounts(user_id: str):
    # Create PayPal account
    paypal_account = Account(
        user_id=user_id,
        account_type="paypal",
        balance=1000.00,  # Demo starting balance
        currency="USD",
        account_number=f"PP-{random.randint(100000, 999999)}"
    )
    await db.accounts.insert_one(paypal_account.model_dump())
    
    # Create Bitcoin account
    bitcoin_account = Account(
        user_id=user_id,
        account_type="bitcoin",
        balance=0.5,  # Demo starting balance
        currency="BTC",
        account_number=f"BTC-{uuid.uuid4().hex[:12].upper()}"
    )
    await db.accounts.insert_one(bitcoin_account.model_dump())


# Auth Routes
@api_router.post("/auth/register", response_model=AuthResponse)
async def register(request: RegisterRequest, response: Response):
    # Check if user exists
    existing_user = await db.users.find_one({"email": request.email})
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Create user
    user = User(
        email=request.email,
        name=request.name,
        password_hash=hash_password(request.password),
        auth_type="jwt"
    )
    await db.users.insert_one(user.model_dump())
    
    # Create session
    session_token = create_session_token(user.id)
    expires = datetime.now(timezone.utc) + timedelta(days=ACCESS_TOKEN_EXPIRE_DAYS)
    session = UserSession(
        user_id=user.id,
        session_token=session_token,
        expires_at=expires
    )
    await db.user_sessions.insert_one(session.model_dump())
    
    # Create default accounts
    await create_default_accounts(user.id)
    
    # Set cookie
    response.set_cookie(
        key="session_token",
        value=session_token,
        httponly=True,
        secure=True,
        samesite="none",
        max_age=ACCESS_TOKEN_EXPIRE_DAYS * 24 * 60 * 60
    )
    
    user_dict = user.model_dump()
    user_dict.pop("password_hash", None)
    
    return AuthResponse(user=user_dict, session_token=session_token)


@api_router.post("/auth/login", response_model=AuthResponse)
async def login(request: LoginRequest, response: Response):
    # Find user
    user = await db.users.find_one({"email": request.email})
    if not user or not user.get("password_hash"):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # Verify password
    if not verify_password(request.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # Create session
    session_token = create_session_token(user["id"])
    expires = datetime.now(timezone.utc) + timedelta(days=ACCESS_TOKEN_EXPIRE_DAYS)
    session = UserSession(
        user_id=user["id"],
        session_token=session_token,
        expires_at=expires
    )
    await db.user_sessions.insert_one(session.model_dump())
    
    # Set cookie
    response.set_cookie(
        key="session_token",
        value=session_token,
        httponly=True,
        secure=True,
        samesite="none",
        max_age=ACCESS_TOKEN_EXPIRE_DAYS * 24 * 60 * 60
    )
    
    user.pop("password_hash", None)
    user.pop("_id", None)
    
    return AuthResponse(user=user, session_token=session_token)


@api_router.post("/auth/demo", response_model=AuthResponse)
async def demo_login(response: Response):
    # Create or get demo user
    demo_email = f"demo-{uuid.uuid4().hex[:8]}@example.com"
    user = User(
        email=demo_email,
        name="Demo User",
        auth_type="demo"
    )
    await db.users.insert_one(user.model_dump())
    
    # Create session
    session_token = create_session_token(user.id)
    expires = datetime.now(timezone.utc) + timedelta(days=ACCESS_TOKEN_EXPIRE_DAYS)
    session = UserSession(
        user_id=user.id,
        session_token=session_token,
        expires_at=expires
    )
    await db.user_sessions.insert_one(session.model_dump())
    
    # Create default accounts
    await create_default_accounts(user.id)
    
    # Set cookie
    response.set_cookie(
        key="session_token",
        value=session_token,
        httponly=True,
        secure=True,
        samesite="none",
        max_age=ACCESS_TOKEN_EXPIRE_DAYS * 24 * 60 * 60
    )
    
    user_dict = user.model_dump()
    user_dict.pop("password_hash", None)
    
    return AuthResponse(user=user_dict, session_token=session_token)


@api_router.get("/auth/session")
async def get_session_data(response: Response, x_session_id: str = Header(...)):
    # Call Emergent auth service
    async with httpx.AsyncClient() as client:
        try:
            resp = await client.get(
                "https://demobackend.emergentagent.com/auth/v1/env/oauth/session-data",
                headers={"X-Session-ID": x_session_id}
            )
            resp.raise_for_status()
            data = resp.json()
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Failed to get session data: {str(e)}")
    
    # Check if user exists
    user = await db.users.find_one({"email": data["email"]})
    
    if not user:
        # Create new user
        new_user = User(
            email=data["email"],
            name=data["name"],
            picture=data.get("picture"),
            auth_type="google"
        )
        await db.users.insert_one(new_user.model_dump())
        user_id = new_user.id
        
        # Create default accounts
        await create_default_accounts(user_id)
    else:
        user_id = user["id"]
    
    # Create session with Emergent session token
    expires = datetime.now(timezone.utc) + timedelta(days=ACCESS_TOKEN_EXPIRE_DAYS)
    session = UserSession(
        user_id=user_id,
        session_token=data["session_token"],
        expires_at=expires
    )
    await db.user_sessions.insert_one(session.model_dump())
    
    # Set cookie
    response.set_cookie(
        key="session_token",
        value=data["session_token"],
        httponly=True,
        secure=True,
        samesite="none",
        max_age=ACCESS_TOKEN_EXPIRE_DAYS * 24 * 60 * 60
    )
    
    # Get user data
    user = await db.users.find_one({"id": user_id})
    user.pop("password_hash", None)
    user.pop("_id", None)
    
    return {
        "user": user,
        "session_token": data["session_token"]
    }


@api_router.get("/auth/me")
async def get_me(authorization: Optional[str] = Header(None), request: Request = None):
    user = await get_current_user(authorization, request)
    return user


@api_router.post("/auth/logout")
async def logout(authorization: Optional[str] = Header(None), request: Request = None, response: Response = None):
    session_token = None
    if request:
        session_token = request.cookies.get("session_token")
    
    if not session_token and authorization:
        session_token = authorization.replace("Bearer ", "")
    
    if session_token:
        await db.user_sessions.delete_many({"session_token": session_token})
    
    if response:
        response.delete_cookie("session_token")
    
    return {"message": "Logged out successfully"}


# Account Routes
@api_router.get("/accounts")
async def get_accounts(authorization: Optional[str] = Header(None), request: Request = None):
    user = await get_current_user(authorization, request)
    accounts = await db.accounts.find({"user_id": user["id"]}).to_list(100)
    for acc in accounts:
        acc.pop("_id", None)
    return accounts


@api_router.get("/accounts/{account_id}")
async def get_account(account_id: str, authorization: Optional[str] = Header(None), request: Request = None):
    user = await get_current_user(authorization, request)
    account = await db.accounts.find_one({"id": account_id, "user_id": user["id"]})
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    account.pop("_id", None)
    return account


# Transaction Routes
@api_router.get("/transactions")
async def get_transactions(authorization: Optional[str] = Header(None), request: Request = None):
    user = await get_current_user(authorization, request)
    transactions = await db.transactions.find({"user_id": user["id"]}).sort("timestamp", -1).to_list(100)
    for txn in transactions:
        txn.pop("_id", None)
    return transactions


@api_router.post("/transactions/send")
async def send_money(request: SendMoneyRequest, authorization: Optional[str] = Header(None), req: Request = None):
    user = await get_current_user(authorization, req)
    
    # Get accounts
    from_account = await db.accounts.find_one({"id": request.from_account_id, "user_id": user["id"]})
    to_account = await db.accounts.find_one({"id": request.to_account_id, "user_id": user["id"]})
    
    if not from_account or not to_account:
        raise HTTPException(status_code=404, detail="Account not found")
    
    # Check balance
    if from_account["balance"] < request.amount:
        raise HTTPException(status_code=400, detail="Insufficient balance")
    
    # Handle currency exchange if needed
    final_amount = request.amount
    if from_account["currency"] != to_account["currency"]:
        # Simulate exchange rate (1 BTC = 50000 USD for demo)
        if from_account["currency"] == "USD" and to_account["currency"] == "BTC":
            final_amount = request.amount / 50000
        elif from_account["currency"] == "BTC" and to_account["currency"] == "USD":
            final_amount = request.amount * 50000
    
    # Update balances
    await db.accounts.update_one(
        {"id": request.from_account_id},
        {"$inc": {"balance": -request.amount}}
    )
    await db.accounts.update_one(
        {"id": request.to_account_id},
        {"$inc": {"balance": final_amount}}
    )
    
    # Create transaction
    transaction = Transaction(
        user_id=user["id"],
        from_account=request.from_account_id,
        to_account=request.to_account_id,
        amount=request.amount,
        currency=from_account["currency"],
        transaction_type="send",
        description=request.description
    )
    await db.transactions.insert_one(transaction.model_dump())
    
    return {"message": "Transaction successful", "transaction": transaction.model_dump()}


# Bitcoin Price
@api_router.get("/bitcoin/price")
async def get_bitcoin_price():
    async with httpx.AsyncClient() as client:
        try:
            resp = await client.get("https://api.coingecko.com/api/v3/simple/price?ids=bitcoin&vs_currencies=usd")
            data = resp.json()
            return {"price": data["bitcoin"]["usd"], "currency": "USD"}
        except Exception as e:
            # Fallback price if API fails
            return {"price": 50000.00, "currency": "USD"}


# Game upgrade definitions
UPGRADES = {
    "auto_clicker_1": {"name": "Basic Auto-Clicker", "cost": 100, "cps": 1, "level_max": 10},
    "auto_clicker_2": {"name": "Advanced Auto-Clicker", "cost": 500, "cps": 5, "level_max": 10},
    "auto_clicker_3": {"name": "Super Auto-Clicker", "cost": 2000, "cps": 20, "level_max": 10},
    "click_multiplier_1": {"name": "Click Power x2", "cost": 250, "multiplier": 2, "level_max": 5},
    "click_multiplier_2": {"name": "Click Power x5", "cost": 1000, "multiplier": 5, "level_max": 5},
    "idle_generator_1": {"name": "Passive Income I", "cost": 1500, "cps": 10, "level_max": 10},
    "idle_generator_2": {"name": "Passive Income II", "cost": 5000, "cps": 50, "level_max": 10},
}

ACHIEVEMENTS = [
    {"id": "first_click", "name": "First Click", "desc": "Click for the first time", "reward": 50, "requirement": {"clicks": 1}},
    {"id": "clicker_100", "name": "Clicking Master", "desc": "Click 100 times", "reward": 100, "requirement": {"clicks": 100}},
    {"id": "clicker_1000", "name": "Click Legend", "desc": "Click 1000 times", "reward": 500, "requirement": {"clicks": 1000}},
    {"id": "rich_1k", "name": "Getting Rich", "desc": "Earn 1,000 coins", "reward": 200, "requirement": {"coins": 1000}},
    {"id": "rich_10k", "name": "Wealthy", "desc": "Earn 10,000 coins", "reward": 1000, "requirement": {"coins": 10000}},
    {"id": "rich_100k", "name": "Millionaire", "desc": "Earn 100,000 coins", "reward": 5000, "requirement": {"coins": 100000}},
    {"id": "first_upgrade", "name": "First Upgrade", "desc": "Purchase your first upgrade", "reward": 100, "requirement": {"upgrades": 1}},
]


async def calculate_offline_earnings(game_state: dict) -> float:
    """Calculate earnings while user was offline"""
    last_active = game_state["last_active"]
    if isinstance(last_active, str):
        last_active = datetime.fromisoformat(last_active.replace('Z', '+00:00'))
    elif not last_active.tzinfo:
        last_active = last_active.replace(tzinfo=timezone.utc)
    
    time_diff = datetime.now(timezone.utc) - last_active
    seconds_offline = time_diff.total_seconds()
    
    # Cap offline earnings at 24 hours
    seconds_offline = min(seconds_offline, 86400)
    
    cps = game_state.get("coins_per_second", 0)
    return cps * seconds_offline


async def check_achievements(game_state: dict) -> List[dict]:
    """Check and return newly unlocked achievements"""
    unlocked = []
    current_achievements = game_state.get("achievements", [])
    
    for achievement in ACHIEVEMENTS:
        if achievement["id"] in current_achievements:
            continue
        
        req = achievement["requirement"]
        if "clicks" in req and game_state.get("total_clicks", 0) >= req["clicks"]:
            unlocked.append(achievement)
        elif "coins" in req and game_state.get("total_coins_earned", 0) >= req["coins"]:
            unlocked.append(achievement)
        elif "upgrades" in req:
            total_upgrades = sum(game_state.get("upgrades", {}).values())
            if total_upgrades >= req["upgrades"]:
                unlocked.append(achievement)
    
    return unlocked


# Game Routes
@api_router.get("/game/state")
async def get_game_state(authorization: Optional[str] = Header(None), request: Request = None):
    user = await get_current_user(authorization, request)
    
    # Get or create game state
    game_state = await db.game_states.find_one({"user_id": user["id"]})
    
    if not game_state:
        # Create new game state
        new_state = GameState(user_id=user["id"])
        await db.game_states.insert_one(new_state.model_dump())
        game_state = new_state.model_dump()
    
    # Calculate offline earnings
    offline_earnings = await calculate_offline_earnings(game_state)
    
    # Check for new achievements
    new_achievements = await check_achievements(game_state)
    
    game_state.pop("_id", None)
    game_state["offline_earnings"] = offline_earnings
    game_state["new_achievements"] = [a["id"] for a in new_achievements]
    game_state["upgrades_available"] = UPGRADES
    game_state["all_achievements"] = ACHIEVEMENTS
    
    return game_state


@api_router.post("/game/click")
async def register_click(authorization: Optional[str] = Header(None), request: Request = None):
    user = await get_current_user(authorization, request)
    
    game_state = await db.game_states.find_one({"user_id": user["id"]})
    if not game_state:
        raise HTTPException(status_code=404, detail="Game state not found")
    
    # Calculate coins earned
    coins_earned = game_state.get("click_value", 1.0)
    
    # Update game state
    await db.game_states.update_one(
        {"user_id": user["id"]},
        {
            "$inc": {
                "coins": coins_earned,
                "total_clicks": 1,
                "total_coins_earned": coins_earned
            },
            "$set": {"last_active": datetime.now(timezone.utc)}
        }
    )
    
    return {"coins_earned": coins_earned, "total_clicks": game_state.get("total_clicks", 0) + 1}


@api_router.post("/game/claim-offline")
async def claim_offline_earnings(authorization: Optional[str] = Header(None), request: Request = None):
    user = await get_current_user(authorization, request)
    
    game_state = await db.game_states.find_one({"user_id": user["id"]})
    if not game_state:
        raise HTTPException(status_code=404, detail="Game state not found")
    
    offline_earnings = await calculate_offline_earnings(game_state)
    
    if offline_earnings > 0:
        await db.game_states.update_one(
            {"user_id": user["id"]},
            {
                "$inc": {
                    "coins": offline_earnings,
                    "total_coins_earned": offline_earnings
                },
                "$set": {"last_active": datetime.now(timezone.utc)}
            }
        )
    
    return {"offline_earnings": offline_earnings}


@api_router.post("/game/upgrade")
async def purchase_upgrade(upgrade_request: UpgradeRequest, authorization: Optional[str] = Header(None), request: Request = None):
    user = await get_current_user(authorization, request)
    
    game_state = await db.game_states.find_one({"user_id": user["id"]})
    if not game_state:
        raise HTTPException(status_code=404, detail="Game state not found")
    
    upgrade_id = upgrade_request.upgrade_id
    if upgrade_id not in UPGRADES:
        raise HTTPException(status_code=404, detail="Upgrade not found")
    
    upgrade = UPGRADES[upgrade_id]
    current_level = game_state.get("upgrades", {}).get(upgrade_id, 0)
    
    if current_level >= upgrade.get("level_max", 999):
        raise HTTPException(status_code=400, detail="Max level reached")
    
    # Calculate cost (increases with level)
    cost = upgrade["cost"] * (1.5 ** current_level)
    
    if game_state.get("coins", 0) < cost:
        raise HTTPException(status_code=400, detail="Insufficient coins")
    
    # Update game state
    new_cps = game_state.get("coins_per_second", 0)
    new_click_value = game_state.get("click_value", 1.0)
    
    if "cps" in upgrade:
        new_cps += upgrade["cps"]
    if "multiplier" in upgrade:
        new_click_value *= upgrade["multiplier"]
    
    await db.game_states.update_one(
        {"user_id": user["id"]},
        {
            "$inc": {"coins": -cost},
            "$set": {
                f"upgrades.{upgrade_id}": current_level + 1,
                "coins_per_second": new_cps,
                "click_value": new_click_value,
                "last_active": datetime.now(timezone.utc)
            }
        }
    )
    
    return {"success": True, "cost": cost, "new_level": current_level + 1}


@api_router.post("/game/claim-daily")
async def claim_daily_bonus(authorization: Optional[str] = Header(None), request: Request = None):
    user = await get_current_user(authorization, request)
    
    game_state = await db.game_states.find_one({"user_id": user["id"]})
    if not game_state:
        raise HTTPException(status_code=404, detail="Game state not found")
    
    last_daily = game_state.get("last_daily_claim")
    current_streak = game_state.get("daily_streak", 0)
    
    can_claim = False
    if not last_daily:
        can_claim = True
    else:
        if isinstance(last_daily, str):
            last_daily = datetime.fromisoformat(last_daily.replace('Z', '+00:00'))
        elif not last_daily.tzinfo:
            last_daily = last_daily.replace(tzinfo=timezone.utc)
        
        time_diff = datetime.now(timezone.utc) - last_daily
        if time_diff.total_seconds() >= 86400:  # 24 hours
            can_claim = True
            # Reset streak if more than 48 hours
            if time_diff.total_seconds() >= 172800:
                current_streak = 0
    
    if not can_claim:
        raise HTTPException(status_code=400, detail="Daily bonus already claimed")
    
    new_streak = current_streak + 1
    bonus = 100 * new_streak  # Increasing bonus with streak
    
    await db.game_states.update_one(
        {"user_id": user["id"]},
        {
            "$inc": {"coins": bonus, "total_coins_earned": bonus},
            "$set": {
                "daily_streak": new_streak,
                "last_daily_claim": datetime.now(timezone.utc),
                "last_active": datetime.now(timezone.utc)
            }
        }
    )
    
    return {"bonus": bonus, "streak": new_streak}


@api_router.post("/game/claim-achievement")
async def claim_achievement(authorization: Optional[str] = Header(None), request: Request = None):
    user = await get_current_user(authorization, request)
    
    game_state = await db.game_states.find_one({"user_id": user["id"]})
    if not game_state:
        raise HTTPException(status_code=404, detail="Game state not found")
    
    new_achievements = await check_achievements(game_state)
    
    total_reward = sum(a["reward"] for a in new_achievements)
    achievement_ids = [a["id"] for a in new_achievements]
    
    if total_reward > 0:
        current_achievements = game_state.get("achievements", [])
        current_achievements.extend(achievement_ids)
        
        await db.game_states.update_one(
            {"user_id": user["id"]},
            {
                "$inc": {"coins": total_reward, "total_coins_earned": total_reward},
                "$set": {
                    "achievements": current_achievements,
                    "last_active": datetime.now(timezone.utc)
                }
            }
        )
    
    return {"achievements": new_achievements, "total_reward": total_reward}


# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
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
