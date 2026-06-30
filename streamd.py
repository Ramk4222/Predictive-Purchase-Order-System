import streamlit as st 
import time
import pandas as pd
import pymysql
import itertools
from sklearn.preprocessing import LabelEncoder
import pickle
st.title("Inventory Management")
st.image("/Users/ramkumarbalusamy/Downloads/project/ram/OIP.jpeg",width=800)
st.title("Get Your Purchase List")
Pizza=st.multiselect("Select Pizza Name",['The Hawaiian Pizza', 'The Classic Deluxe Pizza',
       'The Five Cheese Pizza', 'The Italian Supreme Pizza',
       'The Mexicana Pizza', 'The Thai Chicken Pizza',
       'The Prosciutto and Arugula Pizza', 'The Barbecue Chicken Pizza',
       'The Greek Pizza', 'The Spinach Supreme Pizza',
       'The Green Garden Pizza', 'The Italian Capocollo Pizza',
       'The Spicy Italian Pizza', 'The Spinach Pesto Pizza',
       'The Vegetables + Vegetables Pizza', 'The Southwest Chicken Pizza',
       'The California Chicken Pizza', 'The Pepperoni Pizza',
       'The Chicken Pesto Pizza', 'The Big Meat Pizza',
       'The Calabrese Pizza', 'The Four Cheese Pizza',
       'The Italian Vegetables Pizza', 'The Mediterranean Pizza',
       'The Pepper Salami Pizza', 'The Spinach and Feta Pizza',
       'The Napolitana Pizza', 'The Sicilian Pizza',
       'The Chicken Alfredo Pizza',
       'The Pepperoni, Mushroom, and Peppers Pizza',
       'The Soppressata Pizza', 'The Brie Carre Pizza'])
Pizza_Category=st.multiselect("Select Pizza Category",['Classic', 'Veggie', 'Supreme', 'Chicken'])
Pizza_Size=st.multiselect("Select Pizza Size",['M', 'L', 'S', 'XL', 'XXL'])
date=st.date_input("Choose to Predict")
if Pizza and Pizza_Category and Pizza_Size and date:
   if st.button("Proceed"):
      dates = pd.date_range("2025-09-20", periods=30, freq="D")
      future = pd.DataFrame(
    itertools.product(Pizza_Size,Pizza_Category,Pizza, dates),
    columns=["pizza_size", "pizza_category", "pizza_name", "date"])
      future["Weekday"] = future["date"].dt.weekday
      future["Month"] = future["date"].dt.month
      def get_season(month):
        if month in [12, 1, 2]:
            return "Winter"
        elif month in [3, 4, 5]:
            return "Summer"
        elif month in [6, 7, 8]:
            return "Monsoon"
        else:
            return "Autumn"

      future["season"] = future["Month"].apply(get_season)
      def get_season(date):
        if  date>=5:
            return "Weekday"
        else:
            return "Weekend"

      future["Day_type"] = future["Weekday"].apply(get_season)
      holiday_list = [
    "2015-01-01","2015-01-14","2015-01-26","2015-03-06","2015-04-03",
    "2015-03-28","2015-02-17","2015-05-01","2015-08-15","2015-08-29",
    "2015-10-02","2015-07-18","2015-09-25","2015-10-22","2015-11-11",
    "2015-12-25"
]
      holiday_list = pd.to_datetime(holiday_list)  # convert to datetime
      
      future["Day_sales"] = future["date"].isin(holiday_list).map({True: "Holiday", False: "Normalday"})  
      
      le=pickle.load(open("encoder_ivers.pkl","rb"))
      cols=["season","Day_type","Day_sales","pizza_category","pizza_size","pizza_name"]
      for i in cols:
         future[i]=le[i].transform(future[i])
      future.drop("date",axis=1,inplace=True) 
      clf=pickle.load(open("Model.pkl","rb"))  
      future["predicted_sales"] = clf.predict(future[['pizza_size', 'pizza_category', 'pizza_name', 'Weekday', 'Month',
       'season', 'Day_type', 'Day_sales']])
      cols=["season","Day_type","Day_sales","pizza_category","pizza_size","pizza_name"]
      for i in cols:
         future[i]=le[i].inverse_transform(future[i]) 
      st.badge("Quantity Predicted",icon=":material/check:",color="green") 
      future_pre = future.groupby("pizza_name")["predicted_sales"].sum().reset_index()
      connection = pymysql.connect(
        host="127.0.0.1",
        user="root",
        password="2001",
        database="pizza"
         )
      cursor=connection.cursor()
      cursor.execute("""
             SELECT COALESCE(MAX(Batch_id), 0)
            FROM quantity_need
                 """)

      batch_id = cursor.fetchone()[0] + 1
      for _, row in future_pre.iterrows():
                cursor.execute("""
                INSERT INTO quantity_need
                (Batch_id, Pizza_name, Ingredients_quantity)
                VALUES (%s, %s, %s)
                """,
                (batch_id,
                row['pizza_name'],
                row['predicted_sales']))
      connection.commit()          
      CSV=future_pre.to_csv()   
      st.download_button(label="Download CSV",
      data=CSV,
      file_name="data.csv",
      mime="text/csv",
      icon=":material/download:")  
      query="select * from pizza_ingredient"
      cursor.execute(query)
      t=cursor.fetchall()
      purchase=pd.DataFrame(t,columns=["pizza_name_id","pizza_name","pizza_ingredients","Items_Qty_In_Grams"])
      pivot_df = purchase.pivot_table(
      index="pizza_name",      # rows
      columns="pizza_ingredients",    # unique ingredients
      values="Items_Qty_In_Grams",       # values to fill
      aggfunc="sum",           # in case multiple same ingredient for same pizza
      fill_value=0             # fill missing with 0
       ).reset_index()
      merged_df = pd.merge(pivot_df,future_pre, on="pizza_name", how="left")
        # Multiply ingredient columns by predicted_sales
      ingredient_cols = pivot_df.columns.drop("pizza_name")
      final_df = merged_df.copy()
      final_df[ingredient_cols] = final_df[ingredient_cols].multiply(final_df['predicted_sales'], axis=0)
      ingredient_order = final_df.select_dtypes(include=float).sum().to_dict()

      # Convert dict → DataFrame
      ingredient_order = pd.DataFrame(list(ingredient_order.items()), columns=["Ingredient", "Total_Quantity"])
      
      st.write(ingredient_order)
      cursor.execute("""
             SELECT COALESCE(MAX(Batch_id), 0)
            FROM ingredients_purchase
                 """)

      batch_ids = cursor.fetchone()[0] + 1
      for _, row in ingredient_order.iterrows():
                cursor.execute("""
                INSERT INTO ingredients_purchase
                (Batch_id,ingredients,Quantity)
                VALUES (%s, %s, %s)
                """,
                (batch_ids,
                row['Ingredient'],
                row["Total_Quantity"]))
      connection.commit()          
      order= ingredient_order.to_csv()
      st.download_button(label="Download Purchase CSV",
      data=order,
      file_name="purchase.csv",
      mime="text/csv",
      icon=":material/download:")   
      st.write("Downdload Purchase List 🔗 🛒")
      
 
      
    