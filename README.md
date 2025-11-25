# Requirement Details API

FastAPI application to fetch requirement details from SQL Server using stored procedures.

## Features

- ✅ Async/await support
- ✅ Database connection pooling (configurable)
- ✅ Caching with TTL (5 minutes default)
- ✅ Rate limiting to prevent overload
- ✅ Comprehensive logging
- ✅ User-friendly JSON response keys
- ✅ Health check endpoint
- ✅ Error handling
- ✅ Production-ready configuration

## Installation

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Configure database connection:
   - Copy `.env.example` to `.env`
   - Update database connection details in `.env`

3. Ensure SQL Server ODBC driver is installed:
   - For Windows: Usually pre-installed
   - For Linux: Install `unixodbc` and `odbc-driver-17-for-sql-server`

## Configuration

Environment variables in `.env`:

### Database Settings
- `DB_SERVER`: SQL Server hostname
- `DB_NAME`: Database name
- `DB_USER`: Database username (leave empty for Windows Auth)
- `DB_PASSWORD`: Database password (leave empty for Windows Auth)
- `DB_DRIVER`: ODBC driver name (default: `{ODBC Driver 17 for SQL Server}`)
- `DB_POOL_SIZE`: Connection pool size (default: `20`)

### Performance Settings
- `RATE_LIMIT`: Rate limit per IP (default: `100/minute`)
  - Format: `"number/period"` (e.g., `"100/minute"`, `"1000/hour"`, `"50/second"`)

### Uvicorn Settings (for production scripts)
- `UVICORN_WORKERS`: Number of worker processes (default: `4`)
- `UVICORN_HOST`: Host to bind to (default: `0.0.0.0`)
- `UVICORN_PORT`: Port to bind to (default: `8000`)

## Running the Application

### Development Mode

**Windows (PowerShell):**
```powershell
.\start_dev.ps1
```

**Linux/Mac:**
```bash
chmod +x start_dev.sh
./start_dev.sh
```

**Or manually:**
```bash
uvicorn main:app --reload
```

### Production Mode

**Windows (PowerShell):**
```powershell
.\start_production.ps1
```

**Linux/Mac:**
```bash
chmod +x start_production.sh
./start_production.sh
```

**Or manually:**
```bash
uvicorn main:app --workers 4 --host 0.0.0.0 --port 8000 --log-level info
```

The API will be available at `http://localhost:8000`

## API Endpoints

### Get Requirement Details
```
GET /api/requirement/{requirement_id}?company_id=1
```

**Parameters:**
- `requirement_id` (path): The requirement ID (required)
- `company_id` (query): Company ID (default: 1)

**Rate Limit:** 100 requests per minute per IP (configurable)

**Response:**
```json
{
  "JobTitle": "Software Engineer",
  "City": "New York",
  "ZIPCode": "10001",
  "Duration": "12 months",
  "ShiftTimingFrom": "09:00",
  "ShiftTimingTo": "18:00",
  "HoursPerWeek": 37.5,
  "MinPayRate": 50000.0,
  "MaxPayRate": 80000.0,
  "JobDescription": "Job description here..."
}
```

### Health Check
```
GET /health
```

### API Documentation
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Response Field Mapping

The API maps database column names to user-friendly keys:

| Database Column | API Response Key |
|----------------|------------------|
| JobTitleText | JobTitle |
| CityName | City |
| ZIPCode | ZIPCode |
| RequirementDuration | Duration |
| RequirementShiftTimingFrom | ShiftTimingFrom |
| RequirementShiftTimingTo | ShiftTimingTo |
| RequirementHoursPerWeek | HoursPerWeek |
| MinPayRate | MinPayRate |
| MaxPayRate | MaxPayRate |
| RequirementJobDescription | JobDescription |

## Performance & Scalability

### Current Capacity
- **With caching**: ~1,000-5,000 requests/second (cached responses)
- **Without caching**: ~200-500 requests/second (with 20 connections, 4 workers)
- **Concurrent requests**: ~1,000-2,000 requests

### Optimization Features
- **Connection Pooling**: Configurable pool size (default: 20)
- **Caching**: 5-minute TTL reduces database load
- **Rate Limiting**: Prevents overload and abuse
- **Multiple Workers**: Supports horizontal scaling
- **Async Architecture**: Non-blocking request handling

### Scaling Recommendations
1. **Increase workers** for CPU-bound operations:
   ```bash
   UVICORN_WORKERS=8 uvicorn main:app --workers 8
   ```

2. **Increase connection pool** for high database load:
   ```env
   DB_POOL_SIZE=50
   ```

3. **Use Redis** for distributed caching (replace aiocache):
   - Better for multi-worker deployments
   - Shared cache across instances

4. **Add load balancer** (nginx, HAProxy) for multiple instances

## Logging

Logs are written to:
- **Console**: Standard output
- **File**: `app.log` in the project directory

Log levels:
- `INFO`: General application flow
- `DEBUG`: Detailed debugging information
- `WARNING`: Warning messages
- `ERROR`: Error messages with stack traces

## Monitoring

Monitor the following metrics:
- Request rate and response times (in logs)
- Cache hit/miss ratio (check logs for "Cache hit" vs "Cache miss")
- Database connection pool usage
- Error rates

## Troubleshooting

### Database Connection Errors
- Verify `.env` settings
- Check SQL Server is accessible
- Verify ODBC driver is installed

### Rate Limit Errors
- Adjust `RATE_LIMIT` in `.env` if needed
- Check logs for rate limit violations

### High Memory Usage
- Reduce `DB_POOL_SIZE` if connections are idle
- Consider Redis for caching instead of in-memory

### Performance Issues
- Check database query performance
- Monitor cache hit ratio
- Consider increasing workers or pool size

## Production Deployment

1. Set appropriate environment variables
2. Use production startup script
3. Set up reverse proxy (nginx/Apache)
4. Configure SSL/TLS
5. Set up monitoring and alerting
6. Configure log rotation
7. Use process manager (systemd, supervisor, PM2)

## License

MIT
