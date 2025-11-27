from fastapi import FastAPI, HTTPException
import random
from typing import Dict, Optional
import asyncpg
import json
from contextlib import asynccontextmanager

# Параметры подключения к БД (можно вынести в переменные окружения)
DB_CONFIG = {
    "host": "postgresql-ilyshalit9.alwaysdata.net",
    "port": 5432,
    "user": "ilyshalit9",
    "password": "Gimnaziya9.",
    "database": "ilyshalit9_test"
}

# Глобальный пул подключений
db_pool: Optional[asyncpg.Pool] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Управление жизненным циклом приложения"""
    # Подключение к БД при запуске
    global db_pool
    try:
        db_pool = await asyncpg.create_pool(
            host=DB_CONFIG["host"],
            port=DB_CONFIG["port"],
            user=DB_CONFIG["user"],
            password=DB_CONFIG["password"],
            database=DB_CONFIG["database"],
            min_size=1,
            max_size=10
        )
        print("✅ Подключение к PostgreSQL установлено")
    except Exception as e:
        print(f"❌ Ошибка подключения к БД: {e}")
        db_pool = None
    
    yield
    
    # Закрытие подключения при остановке
    if db_pool:
        await db_pool.close()
        print("✅ Подключение к PostgreSQL закрыто")


app = FastAPI(
    title="Coin Flip API",
    description="API для бросания монетки с сохранением статистики в PostgreSQL",
    version="1.0.0",
    lifespan=lifespan
)


@app.get("/")
async def root():
    """Корневой эндпоинт с информацией об API"""
    return {
        "message": "Coin Flip API",
        "version": "1.0.0",
        "endpoints": {
            "/flip": "Бросить монетку один раз",
            "/flip/{count}": "Бросить монетку несколько раз",
            "/stats": "Получить статистику бросков",
            "/health": "Проверка здоровья сервиса"
        }
    }


@app.get("/flip")
async def flip_coin() -> Dict[str, str]:
    """
    Бросить монетку один раз
    
    Returns:
        Результат броска: "орел" или "решка"
    """
    result = random.choice(["орел", "решка"])
    
    # Сохранение в БД
    if db_pool:
        try:
            orel_count = 1 if result == "орел" else 0
            reshka_count = 1 if result == "решка" else 0
            await db_pool.execute(
                """
                INSERT INTO coin_flip_stats 
                (flip_count, orel_count, reshka_count, orel_percent, reshka_percent, results)
                VALUES ($1, $2, $3, $4, $5, $6)
                """,
                1, orel_count, reshka_count, 
                100.0 if result == "орел" else 0.0,
                100.0 if result == "решка" else 0.0,
                json.dumps([result])
            )
        except Exception as e:
            print(f"Ошибка сохранения в БД: {e}")
    
    return {
        "result": result,
        "message": f"Монетка выпала: {result}"
    }


@app.get("/flip/{count}")
async def flip_multiple(count: int) -> Dict:
    """
    Бросить монетку несколько раз
    
    Args:
        count: Количество бросков (от 1 до 100)
    
    Returns:
        Статистика бросков
    """
    if count < 1:
        raise HTTPException(
            status_code=400,
            detail="Количество бросков должно быть больше 0"
        )
    
    if count > 100:
        raise HTTPException(
            status_code=400,
            detail="Максимальное количество бросков: 100"
        )
    
    results = [random.choice(["орел", "решка"]) for _ in range(count)]
    orel_count = results.count("орел")
    reshka_count = results.count("решка")
    orel_percent = round((orel_count / count) * 100, 2)
    reshka_percent = round((reshka_count / count) * 100, 2)
    
    # Сохранение в БД
    if db_pool:
        try:
            await db_pool.execute(
                """
                INSERT INTO coin_flip_stats 
                (flip_count, orel_count, reshka_count, orel_percent, reshka_percent, results)
                VALUES ($1, $2, $3, $4, $5, $6)
                """,
                count, orel_count, reshka_count, orel_percent, reshka_percent,
                json.dumps(results)
            )
        except Exception as e:
            print(f"Ошибка сохранения в БД: {e}")
    
    return {
        "count": count,
        "results": results,
        "statistics": {
            "орел": orel_count,
            "решка": reshka_count,
            "орел_percent": orel_percent,
            "решка_percent": reshka_percent
        }
    }


@app.get("/health")
async def health_check():
    """Проверка здоровья сервиса"""
    db_status = "connected" if db_pool else "disconnected"
    return {
        "status": "healthy",
        "service": "coin-flip-api",
        "database": db_status
    }


@app.get("/stats")
async def get_stats(limit: int = 10) -> Dict:
    """
    Получить статистику бросков монетки
    
    Args:
        limit: Количество последних записей (по умолчанию 10)
    
    Returns:
        Статистика бросков
    """
    if not db_pool:
        raise HTTPException(
            status_code=503,
            detail="База данных недоступна"
        )
    
    try:
        # Получение последних записей
        records = await db_pool.fetch(
            """
            SELECT 
                id, flip_count, orel_count, reshka_count,
                orel_percent, reshka_percent, results, created_at
            FROM coin_flip_stats
            ORDER BY created_at DESC
            LIMIT $1
            """,
            limit
        )
        
        # Общая статистика
        total_stats = await db_pool.fetchrow(
            """
            SELECT 
                COUNT(*) as total_requests,
                SUM(flip_count) as total_flips,
                SUM(orel_count) as total_orels,
                SUM(reshka_count) as total_reshkas,
                ROUND(AVG(orel_percent), 2) as avg_orel_percent,
                ROUND(AVG(reshka_percent), 2) as avg_reshka_percent
            FROM coin_flip_stats
            """
        )
        
        return {
            "recent_records": [
                {
                    "id": r["id"],
                    "flip_count": r["flip_count"],
                    "orel_count": r["orel_count"],
                    "reshka_count": r["reshka_count"],
                    "orel_percent": float(r["orel_percent"]),
                    "reshka_percent": float(r["reshka_percent"]),
                    "results": r["results"],
                    "created_at": r["created_at"].isoformat()
                }
                for r in records
            ],
            "total_statistics": {
                "total_requests": total_stats["total_requests"],
                "total_flips": total_stats["total_flips"],
                "total_orels": total_stats["total_orels"],
                "total_reshkas": total_stats["total_reshkas"],
                "avg_orel_percent": float(total_stats["avg_orel_percent"]) if total_stats["avg_orel_percent"] else 0,
                "avg_reshka_percent": float(total_stats["avg_reshka_percent"]) if total_stats["avg_reshka_percent"] else 0
            }
        }
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Ошибка получения статистики: {str(e)}"
        )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

