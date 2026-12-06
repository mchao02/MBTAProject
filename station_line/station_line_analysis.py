import pandas as pd
import sqlite3

def station_names(conn):
    query = """SELECT DISTINCT station_name
                FROM station_data"""
    result = pd.read_sql_query(query, conn)
    stations = result["station_name"].to_list()

    return stations

def busiest_stations(conn):
    query = """ SELECT station_name,route_or_line, SUM (gated_entries) AS total_entries
                FROM station_data
                WHERE station_name IN (
                    SELECT station_name
                    FROM station_data
                    GROUP BY station_name
                    ORDER BY SUM(gated_entries) DESC
                     LIMIT 5
                )
                GROUP BY station_name, route_or_line
                ORDER BY total_entries DESC"""
    result = pd.read_sql_query(query, conn)
    return result 



def busiest_stations_by_line(conn):
    query = """ SELECT station_name, route_or_line, SUM (gated_entries) AS total_entries
                FROM station_data
                GROUP BY station_name, route_or_line
                ORDER BY total_entries DESC
                """
    result = pd.read_sql_query(query, conn)
    result = result.groupby("route_or_line").head(1)

    return result 


def route_names(conn):
    query = """SELECT DISTINCT route_or_line
                FROM station_data"""
    result = pd.read_sql_query(query, conn)
    routes = result["route_or_line"].to_list()

    return routes 


def busiest_lines(conn):
    query = """ SELECT route_or_line, SUM (gated_entries) AS total_entries
                FROM station_data
                GROUP BY route_or_line
                ORDER BY total_entries DESC """
    result = pd.read_sql_query(query, conn)

    return result 


def avg_ridership_by_line(conn):
    query = """SELECT route_or_line,
                      SUM(gated_entries) AS total_entries,
                      COUNT(DISTINCT station_name) AS station_count
               FROM station_data
               GROUP BY route_or_line"""
    result = pd.read_sql_query(query, conn)
    result["avg_ridership"] = (
        result["total_entries"] / result["station_count"])
    result = result.sort_values("avg_ridership", ascending=False)
    return result



def station_rankings_by_line(conn, line):
    query = """SELECT station_name, route_or_line,
                      SUM(gated_entries) AS total_entries
               FROM station_data
               WHERE route_or_line = ?
               GROUP BY station_name, route_or_line
               ORDER BY total_entries DESC"""
    result = pd.read_sql_query(query, conn, params=(line,))
    return result



if __name__ == "__main__":
    conn = sqlite3.connect("mbta-data.db")

    print(station_names(conn))
    print(busiest_stations(conn))
    print(busiest_stations_by_line(conn))
    print(route_names(conn))
    print(busiest_lines(conn))
    print(avg_ridership_by_line(conn))
    print(station_rankings_by_line(conn, "Red Line"))

    conn.close()