from mcp.server import MCPServer
from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

from typing import Annotated
from pydantic import Field

import logging
import json

from database.db_connection import open_pool, close_pool,connection_pool
from database.query_executer import execute_query

from database.exceptions import (
    DatabaseQueryTimeoutError,
    DatabasePoolTimeoutError,
    DatabaseConnectionError,
    DatabaseQueryError,
    DatabaseReadOnlyViolationError,
)


# Logging configuration
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# Database lifecycle management
@asynccontextmanager
async def app_lifespan(server: MCPServer) -> AsyncIterator[None]:

    logger.info("Starting Retail Analytics MCP Server...")

    open_pool()
    # logger.info("Database connection pool opened.")

    try:
        connection_pool.wait(timeout=10)
        logger.info("PostgreSQL connection pool is ready.")
        yield

    finally:
        close_pool()
        logger.info("Database connection pool closed.")


# Create MCP server
mcp = MCPServer(
    "Retail Analytics MCP Server",
    lifespan=app_lifespan,
)


# Tool 1: Basic connectivity test
@mcp.tool()
def hello_world() -> str:
    """Verify that the Retail Analytics MCP Server is running."""
    return "Hello! Retail Analytics MCP Server is working."


# Tool 2: Database overview
@mcp.tool()
def get_database_overview() -> str:
    """Retrieve the PostgreSQL database name, connected user,
    and available user tables with estimated row counts."""

    logger.info("Fetching database overview.")

    try:
        database_info = execute_query(
            """
            SELECT
                current_database() AS database_name,
                current_user AS database_user,
                current_timestamp AS checked_at;
            """
        )

        tables = execute_query(
            """
            SELECT
                schemaname AS schema_name,
                relname AS table_name,
                n_live_tup AS estimated_rows
            FROM pg_stat_user_tables
            ORDER BY schemaname, relname;
            """
        )

        result = {
            "database": database_info[0],
            "tables": tables,
        }

        return json.dumps(result, indent=2, default=str)

    except (
        DatabaseQueryTimeoutError,
        DatabasePoolTimeoutError,
        DatabaseConnectionError,
        DatabaseQueryError,
        DatabaseReadOnlyViolationError,
    ) as exc:

        logger.exception("Database overview failed.")
        return f"Database operation failed: {exc}"

# Tool 3: Get top products
@mcp.tool()
def get_top_products(
    limit: Annotated[
        int,
        Field(
            ge=1,
            le=50,
            description="Number of top products to retrieve (1-50)."
        )
    ]
) -> str:
    """Retrieve top products by revenue from delivered orders."""

    logger.info("Fetching top %s products.", limit)

    try:
        query = """
            SELECT
                p.product_id,
                p.product_name,
                p.category,
                SUM(oi.quantity * oi.unit_price) AS total_revenue
            FROM products p
            JOIN order_items oi
                ON p.product_id = oi.product_id
            JOIN orders o
                ON oi.order_id = o.order_id
            WHERE o.status = 'delivered'
            GROUP BY
                p.product_id,
                p.product_name,
                p.category
            ORDER BY total_revenue DESC
            LIMIT %s;
        """

        results = execute_query(query, (limit,))

        return json.dumps(results, indent=2, default=str)

    except (
        DatabaseQueryTimeoutError,
        DatabasePoolTimeoutError,
        DatabaseConnectionError,
        DatabaseQueryError,
        DatabaseReadOnlyViolationError,
    ) as exc:

        logger.exception("Top products query failed.")
        return f"Database operation failed: {exc}"



if __name__ == "__main__":
    mcp.run()