
import mysql.connector

try:
    connection = mysql.connector.connect(
        host="localhost",
        user="root",
        password=input("Enter your MySQL password: "),
        database="shoplytics_ai"
    )

    if connection.is_connected():
        print("SUCCESS: Connected to MySQL!")
        print("Database:", connection.database)

    connection.close()

except mysql.connector.Error as error:
    print("MySQL connection failed:", error)
