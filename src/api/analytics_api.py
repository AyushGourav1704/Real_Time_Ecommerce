from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect, Security, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from fastapi.security.api_key import APIKeyHeader
from boto3.dynamodb.conditions import Attr
import boto3
from decimal import Decimal
import sys, os, asyncio, json, html, logging, re
from datetime import datetime, timedelta, timezone

sys.path.append(os.path.join(os.path.dirname(__file__), "../.."))
from config.settings import AWS_REGION, DYNAMODB_TABLE_METRICS, API_KEY, ALERT_REVENUE_THRESHOLD, ALERT_ORDERS_THRESHOLD

app = FastAPI(title="E-commerce Analytics API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

TEMPLATES_DIR = os.path.join(os.path.dirname(__file__), "templates")

dynamodb = None
table = None

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)

def require_api_key(key: str = Security(api_key_header)):
    if key != API_KEY:
        raise HTTPException(status_code=403, detail="Invalid or missing API key")
    return key

@app.on_event("startup")
def startup():
    global dynamodb, table
    dynamodb = boto3.resource("dynamodb", region_name=AWS_REGION)
    table = dynamodb.Table(DYNAMODB_TABLE_METRICS)


@app.get("/", include_in_schema=False)
def dashboard():
    return FileResponse(os.path.join(TEMPLATES_DIR, "dashboard.html"))


_VALID_KEY = re.compile(r'^[\w#\-\.\s:]+$')

def get_metric(key: str) -> dict:
    if not key or not _VALID_KEY.match(key):
        return {}
    resp = table.get_item(Key={"metric_key": key})
    item = resp.get("Item", {})
    return {k: float(v) if isinstance(v, Decimal) else v for k, v in item.items()}


def no_cache(response: Response):
    response.headers["Cache-Control"] = "no-store"


@app.get("/analytics/summary")
def get_summary(response: Response, _=Depends(require_api_key)):
    no_cache(response)
    return get_metric("global")


@app.get("/analytics/product/{product_id}")
def get_product_metrics(product_id: str, response: Response, _=Depends(require_api_key)):
    no_cache(response)
    safe_id = html.escape(product_id)
    data = get_metric(f"product#{safe_id}")
    if not data:
        raise HTTPException(status_code=404, detail="Product not found")
    return data


@app.get("/analytics/category/{category}")
def get_category_metrics(category: str, response: Response, _=Depends(require_api_key)):
    no_cache(response)
    safe_cat = html.escape(category)
    data = get_metric(f"category#{safe_cat}")
    if not data:
        raise HTTPException(status_code=404, detail="Category not found")
    return data


@app.get("/analytics/revenue/live")
def get_live_revenue(response: Response, _=Depends(require_api_key)):
    no_cache(response)
    results = []
    now = datetime.now(timezone.utc)
    for i in range(5):
        minute = (now - timedelta(minutes=i)).strftime("%Y-%m-%d %H:%M")
        data = get_metric(f"minute#{minute}")
        results.append({
            "minute": minute,
            "revenue": data.get("revenue", 0),
            "orders": data.get("orders", 0),
        })
    return results


@app.get("/analytics/top-products")
def get_top_products(response: Response, _=Depends(require_api_key)):
    no_cache(response)
    items = []
    kwargs = {"FilterExpression": Attr("metric_key").begins_with("product#")}
    while True:
        resp = table.scan(**kwargs)
        items.extend(resp.get("Items", []))
        if "LastEvaluatedKey" not in resp:
            break
        kwargs["ExclusiveStartKey"] = resp["LastEvaluatedKey"]
    products = [
        {k: float(v) if isinstance(v, Decimal) else v for k, v in item.items()}
        for item in items
    ]
    return sorted(products, key=lambda x: x.get("orders", 0), reverse=True)


@app.get("/analytics/alerts")
def get_alerts(_=Depends(require_api_key)):
    """Check if any metrics have crossed alert thresholds."""
    summary = get_metric("global")
    alerts = []
    if summary.get("total_revenue", 0) >= ALERT_REVENUE_THRESHOLD:
        alerts.append({
            "type": "revenue",
            "message": f"Total revenue crossed ${ALERT_REVENUE_THRESHOLD:,.0f}!",
            "value": summary.get("total_revenue", 0),
        })
    if summary.get("total_orders", 0) >= ALERT_ORDERS_THRESHOLD:
        alerts.append({
            "type": "orders",
            "message": f"Total orders crossed {ALERT_ORDERS_THRESHOLD}!",
            "value": summary.get("total_orders", 0),
        })
    return alerts


def build_ws_payload():
    """Collect all data needed for a WebSocket push."""
    summary = get_metric("global")
    now = datetime.now(timezone.utc)
    live = []
    for i in range(5):
        minute = (now - timedelta(minutes=i)).strftime("%Y-%m-%d %H:%M")
        data = get_metric(f"minute#{minute}")
        live.append({"minute": minute, "revenue": data.get("revenue", 0), "orders": data.get("orders", 0)})

    items = []
    kwargs = {"FilterExpression": Attr("metric_key").begins_with("product#")}
    while True:
        resp = table.scan(**kwargs)
        items.extend(resp.get("Items", []))
        if "LastEvaluatedKey" not in resp:
            break
        kwargs["ExclusiveStartKey"] = resp["LastEvaluatedKey"]
    products = sorted(
        [{k: float(v) if isinstance(v, Decimal) else v for k, v in i.items()} for i in items],
        key=lambda x: x.get("orders", 0), reverse=True
    )

    CATEGORIES = [
        "Electronics", "Sports", "Kitchen", "Clothing", "Books",
        "Home", "Beauty", "Toys", "Automotive", "Garden",
        "Office", "Pet Supplies", "Music", "Gaming", "Travel",
        "Food", "Health", "Baby", "Jewelry", "Tools",
    ]
    categories = {}
    for cat in CATEGORIES:
        data = get_metric(f"category#{cat}")
        if data:
            categories[cat] = data

    alerts = []
    if summary.get("total_revenue", 0) >= ALERT_REVENUE_THRESHOLD:
        alerts.append({"type": "revenue", "message": f"Revenue crossed ${ALERT_REVENUE_THRESHOLD:,.0f}!"})
    if summary.get("total_orders", 0) >= ALERT_ORDERS_THRESHOLD:
        alerts.append({"type": "orders", "message": f"Orders crossed {ALERT_ORDERS_THRESHOLD}!"})

    return {"summary": summary, "live": live, "products": products, "categories": categories, "alerts": alerts}


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    api_key = websocket.query_params.get("api_key")
    if api_key != API_KEY:
        await websocket.close(code=4003)
        return
    await websocket.accept()
    loop = asyncio.get_running_loop()
    try:
        while True:
            payload = await loop.run_in_executor(None, build_ws_payload)
            await websocket.send_text(json.dumps(payload))
            await asyncio.sleep(2)
    except WebSocketDisconnect:
        pass
    except Exception as e:
        logging.exception("WebSocket error: %s", e)
