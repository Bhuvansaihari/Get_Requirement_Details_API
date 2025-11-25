"""
FastAPI application for Requirement Details API
"""
import asyncio
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import JSONResponse
from fastapi.encoders import jsonable_encoder
from contextlib import asynccontextmanager
from typing import Dict, Any, Optional
from decimal import Decimal
import pyodbc
from functools import partial
from dotenv import load_dotenv
import json
import logging
import os
import time
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('app.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

from database import get_db_pool, close_db_pool
from cache import get_cached_requirement, set_cached_requirement
from models import RequirementDetailsResponse

# Initialize rate limiter
limiter = Limiter(key_func=get_remote_address)


# Custom JSON encoder to handle Decimal types
class DecimalEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, Decimal):
            return float(obj)
        return super(DecimalEncoder, self).default(obj)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup and shutdown"""
    # Startup
    logger.info("Starting application...")
    pool_size = int(os.getenv("DB_POOL_SIZE", "20"))
    logger.info(f"Initializing database connection pool with size: {pool_size}")
    await get_db_pool()
    logger.info("Application started successfully")
    yield
    # Shutdown
    logger.info("Shutting down application...")
    await close_db_pool()
    logger.info("Application shut down complete")


app = FastAPI(
    title="Requirement Details API",
    description="API to fetch requirement details from SQL Server stored procedure",
    version="1.0.0",
    lifespan=lifespan
)

# Add rate limiter to app
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)


async def run_in_executor(func, *args):
    """Run a blocking function in executor"""
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, func, *args)


def execute_stored_procedure(conn: pyodbc.Connection, requirement_id: int, company_id: int = 1) -> Dict[str, Any]:
    """
    Execute the stored procedure and extract required columns
    This runs in a thread pool since pyodbc is blocking
    """
    cursor = conn.cursor()
    
    try:
        # Execute the stored procedure
        cursor.execute(
            "EXEC [dbo].[Beta_usp_Get_Requirement_Details] @CompanyID=?, @RequirementID=?",
            company_id,
            requirement_id
        )
        
        # Fetch the first result set (main requirement details)
        row = cursor.fetchone()
        
        if not row:
            return None
        
        # Get column names
        columns = [column[0] for column in cursor.description]
        
        # Create a dictionary from the row
        result = dict(zip(columns, row))
        
        # Extract only the required columns and map to user-friendly keys
        mapped_result = {
            "JobTitle": result.get("JobTitleText"),
            "City": result.get("CityName"),
            "ZIPCode": result.get("ZIPCode"),
            "Duration": result.get("RequirementDuration"),
            "ShiftTimingFrom": result.get("RequirementShiftTimingFrom"),
            "ShiftTimingTo": result.get("RequirementShiftTimingTo"),
            "HoursPerWeek": result.get("RequirementHoursPerWeek"),
            "MinPayRate": result.get("MinPayRate"),
            "MaxPayRate": result.get("MaxPayRate"),
            "JobDescription": result.get("RequirementJobDescription")
        }
        
        # Move to next result set if exists (for shift timings)
        while cursor.nextset():
            pass
        
        return mapped_result
        
    except pyodbc.Error as e:
        raise Exception(f"Database error: {str(e)}")
    finally:
        cursor.close()


@app.get("/")
async def root():
    """Root endpoint"""
    logger.info("Root endpoint accessed")
    return {
        "message": "Requirement Details API",
        "version": "1.0.0",
        "endpoints": {
            "get_requirement": "/api/requirement/{requirement_id}",
            "health": "/health"
        }
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    try:
        logger.debug("Health check requested")
        pool = await get_db_pool()
        async with pool.get_connection_context() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT 1")
            cursor.close()
        logger.debug("Health check passed")
        return {"status": "healthy", "database": "connected"}
    except Exception as e:
        logger.error(f"Health check failed: {str(e)}")
        return {"status": "unhealthy", "error": str(e)}


@app.get("/api/requirement/{requirement_id}", response_model=RequirementDetailsResponse)
@limiter.limit(os.getenv("RATE_LIMIT", "100/minute"))
async def get_requirement_details(
    request: Request,
    requirement_id: int,
    company_id: int = Query(1, description="Company ID (default: 1)")
):
    """
    Get requirement details by ID
    
    - **requirement_id**: The requirement ID to fetch
    - **company_id**: Company ID (defaults to 1)
    
    Returns requirement details with user-friendly field names
    """
    start_time = time.time()
    logger.info(f"Request for requirement_id={requirement_id}, company_id={company_id} from {get_remote_address(request)}")
    
    try:
        # Check cache first
        cached_data = await get_cached_requirement(requirement_id)
        if cached_data:
            elapsed = time.time() - start_time
            logger.info(f"Cache hit for requirement_id={requirement_id} (took {elapsed:.3f}s)")
            return RequirementDetailsResponse(**cached_data)
        
        logger.debug(f"Cache miss for requirement_id={requirement_id}, querying database")
        
        # Get database connection from pool
        pool = await get_db_pool()
        
        async with pool.get_connection_context() as conn:
            # Execute stored procedure in executor (since pyodbc is blocking)
            result = await run_in_executor(
                execute_stored_procedure,
                conn,
                requirement_id,
                company_id
            )
            
            if result is None:
                elapsed = time.time() - start_time
                logger.warning(f"Requirement not found: requirement_id={requirement_id} (took {elapsed:.3f}s)")
                raise HTTPException(
                    status_code=404,
                    detail=f"Requirement with ID {requirement_id} not found"
                )
            
            # Cache the result
            await set_cached_requirement(requirement_id, result, ttl=300)
            
            elapsed = time.time() - start_time
            logger.info(f"Successfully fetched requirement_id={requirement_id} from database (took {elapsed:.3f}s)")
            
            return RequirementDetailsResponse(**result)
            
    except HTTPException:
        raise
    except Exception as e:
        elapsed = time.time() - start_time
        logger.error(f"Error fetching requirement_id={requirement_id}: {str(e)} (took {elapsed:.3f}s)", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Error fetching requirement details: {str(e)}"
        )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

