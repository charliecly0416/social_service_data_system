import pymysql
from config import Config


def _get_connection():
    """Create and return a MySQL database connection."""
    return pymysql.connect(
        host=Config.DB_HOST,
        port=Config.DB_PORT,
        user=Config.DB_USER,
        passwd=Config.DB_PASSWORD,
        db=Config.DB_NAME,
        charset='utf8',
    )


def call_db(sql_sen, order='区县', if_order=True):
    """Execute a SELECT query and return results as a list of lists.

    Args:
        sql_sen: SQL SELECT statement.
        order: Column name to sort by (default: '区县').
        if_order: Whether to append ORDER BY clause.

    Returns:
        List of rows, each row as a list of stripped string values.
    """
    try:
        db = _get_connection()
        cursor = db.cursor()
        if if_order:
            cursor.execute(sql_sen + ' order by ' + order)
        else:
            cursor.execute(sql_sen)
        datalist = []
        for item in cursor.fetchall():
            row = [col.strip() if col is not None else 'None' for col in item]
            datalist.append(row)
        cursor.close()
        db.close()
        return datalist
    except pymysql.Error as e:
        print(f"Database query failed: {e}")
        return []


def CRUD_db(sql_sen):
    """Execute an INSERT / UPDATE / DELETE statement.

    Args:
        sql_sen: SQL statement to execute.
    """
    try:
        db = _get_connection()
        cursor = db.cursor()
        cursor.execute(sql_sen)
        db.commit()
        cursor.close()
        db.close()
    except pymysql.Error as e:
        print(f"Database operation failed: {e}")
