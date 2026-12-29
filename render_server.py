from flask import Flask, render_template, request, jsonify, redirect, url_for, session, Response, send_file
from urllib.parse import quote
from dotenv import load_dotenv
from supabase import create_client
import os
import json
import io
import csv
import re
import uuid
import traceback
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta
import pandas as pd
import requests
import threading
import time
import fcntl
from pathlib import Path

# Optional symbol metadata. Keep company_classifications.json beside this file.
# The bundled JSON contains symbol-level industry and AMFI market-cap metadata.
# Symbols absent from the file remain explicitly Unclassified.

# Built-in Indian Equities Classification (AMFI Market Cap & NSE/BSE Sector/Industry)
# Covers Nifty 50, Nifty Next 50, Nifty Midcap 150, Nifty Smallcap 250, and active BSE/NSE stocks.
_BUILTIN_CLASSIFICATIONS = {
    # --- LARGE CAP (AMFI Top 100) ---
    "RELIANCE": {"industry": "Oil, Gas & Consumable Fuels", "market_cap": "Large Cap"},
    "TCS": {"industry": "Information Technology", "market_cap": "Large Cap"},
    "HDFCBANK": {"industry": "Financial Services", "market_cap": "Large Cap"},
    "ICICIBANK": {"industry": "Financial Services", "market_cap": "Large Cap"},
    "BHARTIARTL": {"industry": "Telecommunication", "market_cap": "Large Cap"},
    "SBIN": {"industry": "Financial Services", "market_cap": "Large Cap"},
    "INFY": {"industry": "Information Technology", "market_cap": "Large Cap"},
    "LICI": {"industry": "Financial Services", "market_cap": "Large Cap"},
    "ITC": {"industry": "FMCG", "market_cap": "Large Cap"},
    "HINDUNILVR": {"industry": "FMCG", "market_cap": "Large Cap"},
    "LT": {"industry": "Construction & Engineering", "market_cap": "Large Cap"},
    "BAJFINANCE": {"industry": "Financial Services", "market_cap": "Large Cap"},
    "HCLTECH": {"industry": "Information Technology", "market_cap": "Large Cap"},
    "MARUTI": {"industry": "Automobile & Auto Components", "market_cap": "Large Cap"},
    "SUNPHARMA": {"industry": "Healthcare & Pharma", "market_cap": "Large Cap"},
    "ADANIENT": {"industry": "Metals & Mining", "market_cap": "Large Cap"},
    "KOTAKBANK": {"industry": "Financial Services", "market_cap": "Large Cap"},
    "TITAN": {"industry": "Consumer Durables", "market_cap": "Large Cap"},
    "ONGC": {"industry": "Oil, Gas & Consumable Fuels", "market_cap": "Large Cap"},
    "TATAMOTORS": {"industry": "Automobile & Auto Components", "market_cap": "Large Cap"},
    "NTPC": {"industry": "Power & Utilities", "market_cap": "Large Cap"},
    "AXISBANK": {"industry": "Financial Services", "market_cap": "Large Cap"},
    "DMART": {"industry": "Consumer Services & Retail", "market_cap": "Large Cap"},
    "ADANIPORTS": {"industry": "Logistics & Ports", "market_cap": "Large Cap"},
    "ULTRACEMCO": {"industry": "Construction Materials", "market_cap": "Large Cap"},
    "ASIANPAINT": {"industry": "Consumer Durables", "market_cap": "Large Cap"},
    "COALINDIA": {"industry": "Oil, Gas & Consumable Fuels", "market_cap": "Large Cap"},
    "BAJAJFINSV": {"industry": "Financial Services", "market_cap": "Large Cap"},
    "BAJAJ-AUTO": {"industry": "Automobile & Auto Components", "market_cap": "Large Cap"},
    "POWERGRID": {"industry": "Power & Utilities", "market_cap": "Large Cap"},
    "NESTLEIND": {"industry": "FMCG", "market_cap": "Large Cap"},
    "WIPRO": {"industry": "Information Technology", "market_cap": "Large Cap"},
    "M&M": {"industry": "Automobile & Auto Components", "market_cap": "Large Cap"},
    "IOC": {"industry": "Oil, Gas & Consumable Fuels", "market_cap": "Large Cap"},
    "JIOFIN": {"industry": "Financial Services", "market_cap": "Large Cap"},
    "HAL": {"industry": "Capital Goods & Defence", "market_cap": "Large Cap"},
    "DLF": {"industry": "Realty", "market_cap": "Large Cap"},
    "ADANIPOWER": {"industry": "Power & Utilities", "market_cap": "Large Cap"},
    "JSWSTEEL": {"industry": "Metals & Mining", "market_cap": "Large Cap"},
    "TATASTEEL": {"industry": "Metals & Mining", "market_cap": "Large Cap"},
    "VBL": {"industry": "FMCG", "market_cap": "Large Cap"},
    "SIEMENS": {"industry": "Capital Goods & Defence", "market_cap": "Large Cap"},
    "IRFC": {"industry": "Financial Services", "market_cap": "Large Cap"},
    "ZOMATO": {"industry": "Consumer Services & Retail", "market_cap": "Large Cap"},
    "ETERNAL": {"industry": "Consumer Services & Retail", "market_cap": "Large Cap"},
    "PIDILITIND": {"industry": "Chemicals", "market_cap": "Large Cap"},
    "GRASIM": {"industry": "Construction Materials", "market_cap": "Large Cap"},
    "SBILIFE": {"industry": "Financial Services", "market_cap": "Large Cap"},
    "HDFCLIFE": {"industry": "Financial Services", "market_cap": "Large Cap"},
    "BEL": {"industry": "Capital Goods & Defence", "market_cap": "Large Cap"},
    "LTIM": {"industry": "Information Technology", "market_cap": "Large Cap"},
    "TRENT": {"industry": "Consumer Services & Retail", "market_cap": "Large Cap"},
    "INDIGO": {"industry": "Aviation & Transport", "market_cap": "Large Cap"},
    "PFC": {"industry": "Financial Services", "market_cap": "Large Cap"},
    "RECLTD": {"industry": "Financial Services", "market_cap": "Large Cap"},
    "BANKBARODA": {"industry": "Financial Services", "market_cap": "Large Cap"},
    "PNB": {"industry": "Financial Services", "market_cap": "Large Cap"},
    "GAIL": {"industry": "Oil, Gas & Consumable Fuels", "market_cap": "Large Cap"},
    "BPCL": {"industry": "Oil, Gas & Consumable Fuels", "market_cap": "Large Cap"},
    "TATAPOWER": {"industry": "Power & Utilities", "market_cap": "Large Cap"},
    "ABB": {"industry": "Capital Goods & Defence", "market_cap": "Large Cap"},
    "ADANIGREEN": {"industry": "Power & Utilities", "market_cap": "Large Cap"},
    "ADANIENSOL": {"industry": "Power & Utilities", "market_cap": "Large Cap"},
    "ATGL": {"industry": "Oil, Gas & Consumable Fuels", "market_cap": "Large Cap"},
    "AMBUJACEM": {"industry": "Construction Materials", "market_cap": "Large Cap"},
    "TECHM": {"industry": "Information Technology", "market_cap": "Large Cap"},
    "HINDALCO": {"industry": "Metals & Mining", "market_cap": "Large Cap"},
    "DIVISLAB": {"industry": "Healthcare & Pharma", "market_cap": "Large Cap"},
    "CIPLA": {"industry": "Healthcare & Pharma", "market_cap": "Large Cap"},
    "DRREDDY": {"industry": "Healthcare & Pharma", "market_cap": "Large Cap"},
    "EICHERMOT": {"industry": "Automobile & Auto Components", "market_cap": "Large Cap"},
    "BRITANNIA": {"industry": "FMCG", "market_cap": "Large Cap"},
    "APOLLOHOSP": {"industry": "Healthcare & Pharma", "market_cap": "Large Cap"},
    "TATACONSUM": {"industry": "FMCG", "market_cap": "Large Cap"},
    "HEROMOTOCO": {"industry": "Automobile & Auto Components", "market_cap": "Large Cap"},
    "BAJAJHLDNG": {"industry": "Financial Services", "market_cap": "Large Cap"},
    "CHOLAFIN": {"industry": "Financial Services", "market_cap": "Large Cap"},
    "TVSMOTOR": {"industry": "Automobile & Auto Components", "market_cap": "Large Cap"},
    "HAVELLS": {"industry": "Consumer Durables", "market_cap": "Large Cap"},
    "DABUR": {"industry": "FMCG", "market_cap": "Large Cap"},
    "GODREJCP": {"industry": "FMCG", "market_cap": "Large Cap"},
    "SHREECEM": {"industry": "Construction Materials", "market_cap": "Large Cap"},
    "VEDL": {"industry": "Metals & Mining", "market_cap": "Large Cap"},
    "ZYDUSLIFE": {"industry": "Healthcare & Pharma", "market_cap": "Large Cap"},
    "MANKIND": {"industry": "Healthcare & Pharma", "market_cap": "Large Cap"},
    "TORNTPHARM": {"industry": "Healthcare & Pharma", "market_cap": "Large Cap"},
    "ICICIGI": {"industry": "Financial Services", "market_cap": "Large Cap"},
    "ICICIPRULI": {"industry": "Financial Services", "market_cap": "Large Cap"},
    "SBICARD": {"industry": "Financial Services", "market_cap": "Large Cap"},
    "NAUKRI": {"industry": "Consumer Services & Retail", "market_cap": "Large Cap"},
    "MOTHERSON": {"industry": "Automobile & Auto Components", "market_cap": "Large Cap"},
    "CGPOWER": {"industry": "Capital Goods & Defence", "market_cap": "Large Cap"},
    "LODHA": {"industry": "Realty", "market_cap": "Large Cap"},
    "MACROTECH": {"industry": "Realty", "market_cap": "Large Cap"},
    "JSWENERGY": {"industry": "Power & Utilities", "market_cap": "Large Cap"},
    "NHPC": {"industry": "Power & Utilities", "market_cap": "Large Cap"},
    "UNIONBANK": {"industry": "Financial Services", "market_cap": "Large Cap"},
    "CANBK": {"industry": "Financial Services", "market_cap": "Large Cap"},
    "IOB": {"industry": "Financial Services", "market_cap": "Large Cap"},
    "IDBI": {"industry": "Financial Services", "market_cap": "Large Cap"},
    "BHEL": {"industry": "Capital Goods & Defence", "market_cap": "Large Cap"},
    "JINDALSTEL": {"industry": "Metals & Mining", "market_cap": "Large Cap"},
    "BOSCHLTD": {"industry": "Automobile & Auto Components", "market_cap": "Large Cap"},
    "SOLARINDS": {"industry": "Chemicals", "market_cap": "Large Cap"},
    "INDHOTEL": {"industry": "Hotels & Hospitality", "market_cap": "Large Cap"},
    "MAXHEALTH": {"industry": "Healthcare & Pharma", "market_cap": "Large Cap"},
    "SWIGGY": {"industry": "Consumer Services & Retail", "market_cap": "Large Cap"},
    "HYUNDAI": {"industry": "Automobile & Auto Components", "market_cap": "Large Cap"},
    "NTPCGREEN": {"industry": "Power & Utilities", "market_cap": "Large Cap"},
    "WAAREEENER": {"industry": "Capital Goods & Defence", "market_cap": "Large Cap"},

    # --- MID CAP (AMFI Rank 101-250) ---
    "SUZLON": {"industry": "Capital Goods & Defence", "market_cap": "Mid Cap"},
    "SJVN": {"industry": "Power & Utilities", "market_cap": "Mid Cap"},
    "IRCTC": {"industry": "Consumer Services & Retail", "market_cap": "Mid Cap"},
    "RVNL": {"industry": "Construction & Engineering", "market_cap": "Mid Cap"},
    "MAZDOCK": {"industry": "Capital Goods & Defence", "market_cap": "Mid Cap"},
    "COCHINSHIP": {"industry": "Capital Goods & Defence", "market_cap": "Mid Cap"},
    "HUDCO": {"industry": "Financial Services", "market_cap": "Mid Cap"},
    "IREDA": {"industry": "Financial Services", "market_cap": "Mid Cap"},
    "NBCC": {"industry": "Construction & Engineering", "market_cap": "Mid Cap"},
    "NLCINDIA": {"industry": "Power & Utilities", "market_cap": "Mid Cap"},
    "MRPL": {"industry": "Oil, Gas & Consumable Fuels", "market_cap": "Mid Cap"},
    "OIL": {"industry": "Oil, Gas & Consumable Fuels", "market_cap": "Mid Cap"},
    "HINDPETRO": {"industry": "Oil, Gas & Consumable Fuels", "market_cap": "Mid Cap"},
    "PETRONET": {"industry": "Oil, Gas & Consumable Fuels", "market_cap": "Mid Cap"},
    "IGL": {"industry": "Oil, Gas & Consumable Fuels", "market_cap": "Mid Cap"},
    "MGL": {"industry": "Oil, Gas & Consumable Fuels", "market_cap": "Mid Cap"},
    "GUJGASLTD": {"industry": "Oil, Gas & Consumable Fuels", "market_cap": "Mid Cap"},
    "GSPL": {"industry": "Oil, Gas & Consumable Fuels", "market_cap": "Mid Cap"},
    "TORNTPOWER": {"industry": "Power & Utilities", "market_cap": "Mid Cap"},
    "CESC": {"industry": "Power & Utilities", "market_cap": "Mid Cap"},
    "KPITTECH": {"industry": "Information Technology", "market_cap": "Mid Cap"},
    "TATAELXSI": {"industry": "Information Technology", "market_cap": "Mid Cap"},
    "PERSISTENT": {"industry": "Information Technology", "market_cap": "Mid Cap"},
    "COFORGE": {"industry": "Information Technology", "market_cap": "Mid Cap"},
    "MPHASIS": {"industry": "Information Technology", "market_cap": "Mid Cap"},
    "LTTS": {"industry": "Information Technology", "market_cap": "Mid Cap"},
    "OFSS": {"industry": "Information Technology", "market_cap": "Mid Cap"},
    "DIXON": {"industry": "Consumer Durables", "market_cap": "Mid Cap"},
    "POLYCAB": {"industry": "Capital Goods & Defence", "market_cap": "Mid Cap"},
    "KEI": {"industry": "Capital Goods & Defence", "market_cap": "Mid Cap"},
    "CUMMINSIND": {"industry": "Capital Goods & Defence", "market_cap": "Mid Cap"},
    "THERMAX": {"industry": "Capital Goods & Defence", "market_cap": "Mid Cap"},
    "BHARATFORG": {"industry": "Automobile & Auto Components", "market_cap": "Mid Cap"},
    "ASHOKLEY": {"industry": "Automobile & Auto Components", "market_cap": "Mid Cap"},
    "ESCORTS": {"industry": "Automobile & Auto Components", "market_cap": "Mid Cap"},
    "APOLLOTYRE": {"industry": "Automobile & Auto Components", "market_cap": "Mid Cap"},
    "BALKRISIND": {"industry": "Automobile & Auto Components", "market_cap": "Mid Cap"},
    "MRF": {"industry": "Automobile & Auto Components", "market_cap": "Mid Cap"},
    "EXIDEIND": {"industry": "Automobile & Auto Components", "market_cap": "Mid Cap"},
    "ARE&M": {"industry": "Automobile & Auto Components", "market_cap": "Mid Cap"},
    "SONACOMS": {"industry": "Automobile & Auto Components", "market_cap": "Mid Cap"},
    "TIINDIA": {"industry": "Automobile & Auto Components", "market_cap": "Mid Cap"},
    "UNO-MINDA": {"industry": "Automobile & Auto Components", "market_cap": "Mid Cap"},
    "UNOMINDA": {"industry": "Automobile & Auto Components", "market_cap": "Mid Cap"},
    "FEDERALBNK": {"industry": "Financial Services", "market_cap": "Mid Cap"},
    "IDFCFIRSTB": {"industry": "Financial Services", "market_cap": "Mid Cap"},
    "INDUSINDBK": {"industry": "Financial Services", "market_cap": "Mid Cap"},
    "BANDHANBNK": {"industry": "Financial Services", "market_cap": "Mid Cap"},
    "AUBANK": {"industry": "Financial Services", "market_cap": "Mid Cap"},
    "INDIANB": {"industry": "Financial Services", "market_cap": "Mid Cap"},
    "BANKINDIA": {"industry": "Financial Services", "market_cap": "Mid Cap"},
    "MAHABANK": {"industry": "Financial Services", "market_cap": "Mid Cap"},
    "UCOBANK": {"industry": "Financial Services", "market_cap": "Mid Cap"},
    "CENTRALBK": {"industry": "Financial Services", "market_cap": "Mid Cap"},
    "YESBANK": {"industry": "Financial Services", "market_cap": "Mid Cap"},
    "MUTHOOTFIN": {"industry": "Financial Services", "market_cap": "Mid Cap"},
    "MANAPPURAM": {"industry": "Financial Services", "market_cap": "Mid Cap"},
    "SHRIRAMFIN": {"industry": "Financial Services", "market_cap": "Large Cap"},
    "LICHSGFIN": {"industry": "Financial Services", "market_cap": "Mid Cap"},
    "M&MFIN": {"industry": "Financial Services", "market_cap": "Mid Cap"},
    "LTF": {"industry": "Financial Services", "market_cap": "Mid Cap"},
    "POONAWALLA": {"industry": "Financial Services", "market_cap": "Mid Cap"},
    "ABCAPITAL": {"industry": "Financial Services", "market_cap": "Mid Cap"},
    "SUNDARMFIN": {"industry": "Financial Services", "market_cap": "Mid Cap"},
    "MFSL": {"industry": "Financial Services", "market_cap": "Mid Cap"},
    "HDFCAMC": {"industry": "Financial Services", "market_cap": "Large Cap"},
    "NAM-INDIA": {"industry": "Financial Services", "market_cap": "Mid Cap"},
    "MOTILALOFS": {"industry": "Financial Services", "market_cap": "Mid Cap"},
    "BSE": {"industry": "Financial Services", "market_cap": "Mid Cap"},
    "MCX": {"industry": "Financial Services", "market_cap": "Mid Cap"},
    "CDSL": {"industry": "Financial Services", "market_cap": "Mid Cap"},
    "ANGELONE": {"industry": "Financial Services", "market_cap": "Mid Cap"},
    "360ONE": {"industry": "Financial Services", "market_cap": "Mid Cap"},
    "NUVAMA": {"industry": "Financial Services", "market_cap": "Mid Cap"},
    "KFINTECH": {"industry": "Financial Services", "market_cap": "Mid Cap"},
    "CAMS": {"industry": "Financial Services", "market_cap": "Mid Cap"},
    "POLICYBZR": {"industry": "Financial Services", "market_cap": "Mid Cap"},
    "PAYTM": {"industry": "Financial Services", "market_cap": "Mid Cap"},
    "TATACAP": {"industry": "Financial Services", "market_cap": "Large Cap"},
    "GODREJPROP": {"industry": "Realty", "market_cap": "Mid Cap"},
    "OBEROIRLTY": {"industry": "Realty", "market_cap": "Mid Cap"},
    "PHOENIXLTD": {"industry": "Realty", "market_cap": "Mid Cap"},
    "PRESTIGE": {"industry": "Realty", "market_cap": "Mid Cap"},
    "BRIGADE": {"industry": "Realty", "market_cap": "Mid Cap"},
    "SOBHA": {"industry": "Realty", "market_cap": "Small Cap"},
    "GODREJAGRO": {"industry": "FMCG", "market_cap": "Mid Cap"},
    "GODREJIND": {"industry": "Chemicals", "market_cap": "Mid Cap"},
    "MARICO": {"industry": "FMCG", "market_cap": "Large Cap"},
    "COLPAL": {"industry": "FMCG", "market_cap": "Mid Cap"},
    "PGHH": {"industry": "FMCG", "market_cap": "Mid Cap"},
    "UBL": {"industry": "FMCG", "market_cap": "Mid Cap"},
    "UNITDSPR": {"industry": "FMCG", "market_cap": "Large Cap"},
    "RADICO": {"industry": "FMCG", "market_cap": "Mid Cap"},
    "EMAMILTD": {"industry": "FMCG", "market_cap": "Mid Cap"},
    "JUBLFOOD": {"industry": "Consumer Services & Retail", "market_cap": "Mid Cap"},
    "DEVYANI": {"industry": "Consumer Services & Retail", "market_cap": "Mid Cap"},
    "KALYANKJIL": {"industry": "Consumer Durables", "market_cap": "Mid Cap"},
    "VOLTAS": {"industry": "Consumer Durables", "market_cap": "Mid Cap"},
    "BLUESTARCO": {"industry": "Consumer Durables", "market_cap": "Mid Cap"},
    "CROMPTON": {"industry": "Consumer Durables", "market_cap": "Mid Cap"},
    "WHIRLPOOL": {"industry": "Consumer Durables", "market_cap": "Mid Cap"},
    "BATAINDIA": {"industry": "Consumer Durables", "market_cap": "Mid Cap"},
    "METROBRAND": {"industry": "Consumer Durables", "market_cap": "Mid Cap"},
    "PAGEIND": {"industry": "Textiles & Apparel", "market_cap": "Mid Cap"},
    "KPRMILL": {"industry": "Textiles & Apparel", "market_cap": "Mid Cap"},
    "TRIDENT": {"industry": "Textiles & Apparel", "market_cap": "Small Cap"},
    "AUROPHARMA": {"industry": "Healthcare & Pharma", "market_cap": "Mid Cap"},
    "LUPIN": {"industry": "Healthcare & Pharma", "market_cap": "Mid Cap"},
    "ALKEM": {"industry": "Healthcare & Pharma", "market_cap": "Mid Cap"},
    "BIOCON": {"industry": "Healthcare & Pharma", "market_cap": "Mid Cap"},
    "GLENMARK": {"industry": "Healthcare & Pharma", "market_cap": "Mid Cap"},
    "IPCALAB": {"industry": "Healthcare & Pharma", "market_cap": "Mid Cap"},
    "LAURUSLABS": {"industry": "Healthcare & Pharma", "market_cap": "Mid Cap"},
    "GRANULES": {"industry": "Healthcare & Pharma", "market_cap": "Small Cap"},
    "SYNGENE": {"industry": "Healthcare & Pharma", "market_cap": "Mid Cap"},
    "FORTIS": {"industry": "Healthcare & Pharma", "market_cap": "Mid Cap"},
    "MEDANTA": {"industry": "Healthcare & Pharma", "market_cap": "Mid Cap"},
    "NH": {"industry": "Healthcare & Pharma", "market_cap": "Mid Cap"},
    "LALPATHLAB": {"industry": "Healthcare & Pharma", "market_cap": "Mid Cap"},
    "METROPOLIS": {"industry": "Healthcare & Pharma", "market_cap": "Small Cap"},
    "PIIND": {"industry": "Chemicals", "market_cap": "Mid Cap"},
    "UPL": {"industry": "Chemicals", "market_cap": "Mid Cap"},
    "SRF": {"industry": "Chemicals", "market_cap": "Mid Cap"},
    "DEEPAKNTR": {"industry": "Chemicals", "market_cap": "Mid Cap"},
    "ATUL": {"industry": "Chemicals", "market_cap": "Mid Cap"},
    "NAVINFLUOR": {"industry": "Chemicals", "market_cap": "Mid Cap"},
    "FLUOROCHEM": {"industry": "Chemicals", "market_cap": "Mid Cap"},
    "TATACHEM": {"industry": "Chemicals", "market_cap": "Mid Cap"},
    "AARTIIND": {"industry": "Chemicals", "market_cap": "Mid Cap"},
    "CLEAN": {"industry": "Chemicals", "market_cap": "Mid Cap"},
    "COROMANDEL": {"industry": "Chemicals & Fertilizers", "market_cap": "Mid Cap"},
    "CHAMBLFERT": {"industry": "Chemicals & Fertilizers", "market_cap": "Mid Cap"},
    "FACT": {"industry": "Chemicals & Fertilizers", "market_cap": "Mid Cap"},
    "SAIL": {"industry": "Metals & Mining", "market_cap": "Mid Cap"},
    "NMDC": {"industry": "Metals & Mining", "market_cap": "Mid Cap"},
    "NATIONALUM": {"industry": "Metals & Mining", "market_cap": "Mid Cap"},
    "HINDCOPPER": {"industry": "Metals & Mining", "market_cap": "Mid Cap"},
    "APLAPOLLO": {"industry": "Metals & Mining", "market_cap": "Mid Cap"},
    "JINDALSAW": {"industry": "Metals & Mining", "market_cap": "Small Cap"},
    "ACC": {"industry": "Construction Materials", "market_cap": "Mid Cap"},
    "DALBHARAT": {"industry": "Construction Materials", "market_cap": "Mid Cap"},
    "JKCEMENT": {"industry": "Construction Materials", "market_cap": "Mid Cap"},
    "RAMCOCEM": {"industry": "Construction Materials", "market_cap": "Mid Cap"},
    "ASTRAL": {"industry": "Capital Goods & Defence", "market_cap": "Mid Cap"},
    "SUPREMEIND": {"industry": "Capital Goods & Defence", "market_cap": "Mid Cap"},
    "CONCOR": {"industry": "Logistics & Ports", "market_cap": "Mid Cap"},
    "DELHIVERY": {"industry": "Logistics & Ports", "market_cap": "Mid Cap"},
    "GMRINFRA": {"industry": "Infrastructure & Airports", "market_cap": "Mid Cap"},
    "GMRAIRPORT": {"industry": "Infrastructure & Airports", "market_cap": "Mid Cap"},
    "IRB": {"industry": "Construction & Engineering", "market_cap": "Mid Cap"},
    "KPIL": {"industry": "Construction & Engineering", "market_cap": "Mid Cap"},
    "KEC": {"industry": "Construction & Engineering", "market_cap": "Mid Cap"},
    "IDEA": {"industry": "Telecommunication", "market_cap": "Mid Cap"},
    "INDUSTOWER": {"industry": "Telecommunication", "market_cap": "Large Cap"},
    "TATACOMM": {"industry": "Telecommunication", "market_cap": "Mid Cap"},
    "SUNTV": {"industry": "Media & Entertainment", "market_cap": "Mid Cap"},
    "ZEEL": {"industry": "Media & Entertainment", "market_cap": "Small Cap"},
    "PVRINOX": {"industry": "Media & Entertainment", "market_cap": "Small Cap"},
    "PREMIERENE": {"industry": "Capital Goods & Defence", "market_cap": "Mid Cap"},
    "OLAELEC": {"industry": "Automobile & Auto Components", "market_cap": "Mid Cap"},
    "FIRSTCRY": {"industry": "Consumer Services & Retail", "market_cap": "Mid Cap"},
    "BRAINBEES": {"industry": "Consumer Services & Retail", "market_cap": "Mid Cap"},
    "KAYNES": {"industry": "Capital Goods & Defence", "market_cap": "Mid Cap"},
    "SYRMA": {"industry": "Capital Goods & Defence", "market_cap": "Small Cap"},

    # --- SMALL CAP & ACTIVE PORTFOLIO STOCKS (AMFI Rank 251+) ---
    "TEXRAIL": {"industry": "Capital Goods & Defence", "market_cap": "Small Cap"},
    "TEXRAIL-EQ": {"industry": "Capital Goods & Defence", "market_cap": "Small Cap"},
    "TEXRAIL EQ": {"industry": "Capital Goods & Defence", "market_cap": "Small Cap"},
    "TITAGARH": {"industry": "Capital Goods & Defence", "market_cap": "Mid Cap"},
    "JWL": {"industry": "Capital Goods & Defence", "market_cap": "Small Cap"},
    "BEML": {"industry": "Capital Goods & Defence", "market_cap": "Small Cap"},
    "GRSE": {"industry": "Capital Goods & Defence", "market_cap": "Mid Cap"},
    "BDL": {"industry": "Capital Goods & Defence", "market_cap": "Mid Cap"},
    "DATAPATTNS": {"industry": "Capital Goods & Defence", "market_cap": "Small Cap"},
    "PARAS": {"industry": "Capital Goods & Defence", "market_cap": "Small Cap"},
    "MTARTECH": {"industry": "Capital Goods & Defence", "market_cap": "Small Cap"},
    "KERNEX": {"industry": "Capital Goods & Defence", "market_cap": "Small Cap"},
    "HBLENGINE": {"industry": "Capital Goods & Defence", "market_cap": "Small Cap"},
    "HBLPOWER": {"industry": "Capital Goods & Defence", "market_cap": "Small Cap"},
    "IEX": {"industry": "Financial Services", "market_cap": "Small Cap"},
    "JAINREC": {"industry": "Metals & Mining", "market_cap": "Small Cap"},
    "VASCONEQ": {"industry": "Construction & Engineering", "market_cap": "Small Cap"},
    "SULA": {"industry": "FMCG", "market_cap": "Small Cap"},
    "ALUFLUOR": {"industry": "Chemicals", "market_cap": "Small Cap"},
    "ADROITINFO": {"industry": "Information Technology", "market_cap": "Small Cap"},
    "DHAMPURSUG": {"industry": "FMCG & Sugar", "market_cap": "Small Cap"},
    "DBOL": {"industry": "FMCG & Sugar", "market_cap": "Small Cap"},
    "BALRAMCHIN": {"industry": "FMCG & Sugar", "market_cap": "Small Cap"},
    "RENUKA": {"industry": "FMCG & Sugar", "market_cap": "Small Cap"},
    "TRIVENI": {"industry": "FMCG & Sugar", "market_cap": "Small Cap"},
    "EIDPARRY": {"industry": "FMCG & Sugar", "market_cap": "Small Cap"},
    "PRAJIND": {"industry": "Capital Goods & Defence", "market_cap": "Small Cap"},
    "BCG": {"industry": "Information Technology", "market_cap": "Small Cap"},
    "VIMTALABS": {"industry": "Healthcare & Pharma", "market_cap": "Small Cap"},
    "HFCL": {"industry": "Telecommunication", "market_cap": "Small Cap"},
    "STLTECH": {"industry": "Telecommunication", "market_cap": "Small Cap"},
    "TEJASNET": {"industry": "Telecommunication", "market_cap": "Mid Cap"},
    "ITI": {"industry": "Telecommunication", "market_cap": "Mid Cap"},
    "TTML": {"industry": "Telecommunication", "market_cap": "Small Cap"},
    "RCOM": {"industry": "Telecommunication", "market_cap": "Small Cap"},
    "RPOWER": {"industry": "Power & Utilities", "market_cap": "Small Cap"},
    "RELINFRA": {"industry": "Infrastructure & Airports", "market_cap": "Small Cap"},
    "JPPOWER": {"industry": "Power & Utilities", "market_cap": "Small Cap"},
    "JPASSOCIAT": {"industry": "Construction & Engineering", "market_cap": "Small Cap"},
    "RTNPOWER": {"industry": "Power & Utilities", "market_cap": "Small Cap"},
    "RTNINDIA": {"industry": "Consumer Services & Retail", "market_cap": "Small Cap"},
    "ORIENTGREEN": {"industry": "Power & Utilities", "market_cap": "Small Cap"},
    "INOXWIND": {"industry": "Capital Goods & Defence", "market_cap": "Mid Cap"},
    "INOXGREEN": {"industry": "Power & Utilities", "market_cap": "Small Cap"},
    "SWARAJENG": {"industry": "Automobile & Auto Components", "market_cap": "Small Cap"},
    "OLECTRA": {"industry": "Automobile & Auto Components", "market_cap": "Small Cap"},
    "JBMA": {"industry": "Automobile & Auto Components", "market_cap": "Small Cap"},
    "GREAVESCOT": {"industry": "Automobile & Auto Components", "market_cap": "Small Cap"},
    "HCC": {"industry": "Construction & Engineering", "market_cap": "Small Cap"},
    "NCC": {"industry": "Construction & Engineering", "market_cap": "Small Cap"},
    "PNCINFRA": {"industry": "Construction & Engineering", "market_cap": "Small Cap"},
    "ENGINERSIN": {"industry": "Construction & Engineering", "market_cap": "Small Cap"},
    "RITES": {"industry": "Construction & Engineering", "market_cap": "Small Cap"},
    "IRCON": {"industry": "Construction & Engineering", "market_cap": "Mid Cap"},
    "RAILTEL": {"industry": "Telecommunication", "market_cap": "Small Cap"},
    "MMTC": {"industry": "Metals & Mining", "market_cap": "Small Cap"},
    "MSTCLTD": {"industry": "Consumer Services & Retail", "market_cap": "Small Cap"},
    "MOIL": {"industry": "Metals & Mining", "market_cap": "Small Cap"},
    "KIOCL": {"industry": "Metals & Mining", "market_cap": "Small Cap"},
    "GMDCLTD": {"industry": "Metals & Mining", "market_cap": "Small Cap"},
    "GRAPHITE": {"industry": "Capital Goods & Defence", "market_cap": "Small Cap"},
    "HEG": {"industry": "Capital Goods & Defence", "market_cap": "Small Cap"},
    "RCF": {"industry": "Chemicals & Fertilizers", "market_cap": "Small Cap"},
    "NFL": {"industry": "Chemicals & Fertilizers", "market_cap": "Small Cap"},
    "GNFC": {"industry": "Chemicals & Fertilizers", "market_cap": "Small Cap"},
    "GSFC": {"industry": "Chemicals & Fertilizers", "market_cap": "Small Cap"},
    "DEEPAKFERT": {"industry": "Chemicals & Fertilizers", "market_cap": "Small Cap"},
    "PARADEEP": {"industry": "Chemicals & Fertilizers", "market_cap": "Small Cap"},
    "BECTORFOOD": {"industry": "FMCG", "market_cap": "Small Cap"},
    "LTFOODS": {"industry": "FMCG", "market_cap": "Small Cap"},
    "KRBL": {"industry": "FMCG", "market_cap": "Small Cap"},
    "AVANTIFEED": {"industry": "FMCG", "market_cap": "Small Cap"},
    "APEX": {"industry": "FMCG", "market_cap": "Small Cap"},
    "WATERBASE": {"industry": "FMCG", "market_cap": "Small Cap"},
    "HATSUN": {"industry": "FMCG", "market_cap": "Mid Cap"},
    "DODLA": {"industry": "FMCG", "market_cap": "Small Cap"},
    "HERITGFOOD": {"industry": "FMCG", "market_cap": "Small Cap"},
    "ZYDUSWELL": {"industry": "FMCG", "market_cap": "Small Cap"},
    "BAJAJCON": {"industry": "FMCG", "market_cap": "Small Cap"},
    "JYOTHYLAB": {"industry": "FMCG", "market_cap": "Small Cap"},
    "KARURVYSYA": {"industry": "Financial Services", "market_cap": "Small Cap"},
    "CUB": {"industry": "Financial Services", "market_cap": "Small Cap"},
    "RBLBANK": {"industry": "Financial Services", "market_cap": "Small Cap"},
    "SOUTHBANK": {"industry": "Financial Services", "market_cap": "Small Cap"},
    "J&KBANK": {"industry": "Financial Services", "market_cap": "Small Cap"},
    "KTKBANK": {"industry": "Financial Services", "market_cap": "Small Cap"},
    "DCBBANK": {"industry": "Financial Services", "market_cap": "Small Cap"},
    "CSBBANK": {"industry": "Financial Services", "market_cap": "Small Cap"},
    "EQUITASBNK": {"industry": "Financial Services", "market_cap": "Small Cap"},
    "UJJIVANSFB": {"industry": "Financial Services", "market_cap": "Small Cap"},
    "IDFC": {"industry": "Financial Services", "market_cap": "Small Cap"},
    "IFCI": {"industry": "Financial Services", "market_cap": "Small Cap"},
    "PNBHOUSING": {"industry": "Financial Services", "market_cap": "Mid Cap"},
    "CANFINHOME": {"industry": "Financial Services", "market_cap": "Small Cap"},
    "AAVAS": {"industry": "Financial Services", "market_cap": "Small Cap"},
    "HOMEFIRST": {"industry": "Financial Services", "market_cap": "Small Cap"},
    "APTUS": {"industry": "Financial Services", "market_cap": "Small Cap"},
    "CREDITACC": {"industry": "Financial Services", "market_cap": "Small Cap"},
    "CHOLAHLDNG": {"industry": "Financial Services", "market_cap": "Mid Cap"},
    "JMFINANCIL": {"industry": "Financial Services", "market_cap": "Small Cap"},
    "EDELWEISS": {"industry": "Financial Services", "market_cap": "Small Cap"},
    "IIFL": {"industry": "Financial Services", "market_cap": "Small Cap"},
    "GEOJITFSL": {"industry": "Financial Services", "market_cap": "Small Cap"},
    "SHAREINDIA": {"industry": "Financial Services", "market_cap": "Small Cap"},
    "CHOICEIN": {"industry": "Financial Services", "market_cap": "Small Cap"},
    "TANLA": {"industry": "Information Technology", "market_cap": "Small Cap"},
    "ROUTE": {"industry": "Information Technology", "market_cap": "Small Cap"},
    "HAPPSTMNDS": {"industry": "Information Technology", "market_cap": "Small Cap"},
    "BSOFT": {"industry": "Information Technology", "market_cap": "Small Cap"},
    "CYIENT": {"industry": "Information Technology", "market_cap": "Mid Cap"},
    "ZENSARTECH": {"industry": "Information Technology", "market_cap": "Small Cap"},
    "SONATSOFTW": {"industry": "Information Technology", "market_cap": "Small Cap"},
    "INTELLECT": {"industry": "Information Technology", "market_cap": "Small Cap"},
    "NEWGEN": {"industry": "Information Technology", "market_cap": "Small Cap"},
    "LATENTVIEW": {"industry": "Information Technology", "market_cap": "Small Cap"},
    "NETWEB": {"industry": "Information Technology", "market_cap": "Small Cap"},
    "SUBEXLTD": {"industry": "Information Technology", "market_cap": "Small Cap"},
    "VAKRANGEE": {"industry": "Information Technology", "market_cap": "Small Cap"},
    "TRITURBINE": {"industry": "Capital Goods & Defence", "market_cap": "Mid Cap"},
    "ELECON": {"industry": "Capital Goods & Defence", "market_cap": "Small Cap"},
    "ELGIEQUIP": {"industry": "Capital Goods & Defence", "market_cap": "Mid Cap"},
    "GRINDWELL": {"industry": "Capital Goods & Defence", "market_cap": "Mid Cap"},
    "CARBORUNIV": {"industry": "Capital Goods & Defence", "market_cap": "Mid Cap"},
    "CDSL": {"industry": "Financial Services", "market_cap": "Mid Cap"},
    "ANGELONE": {"industry": "Financial Services", "market_cap": "Mid Cap"},
    "BSE": {"industry": "Financial Services", "market_cap": "Mid Cap"},
    "MCX": {"industry": "Financial Services", "market_cap": "Mid Cap"},
    "IEX": {"industry": "Financial Services", "market_cap": "Small Cap"},
    "CAMS": {"industry": "Financial Services", "market_cap": "Mid Cap"},
    "KFINTECH": {"industry": "Financial Services", "market_cap": "Mid Cap"},
    "FINCABLES": {"industry": "Capital Goods & Defence", "market_cap": "Small Cap"},
    "FINPIPE": {"industry": "Capital Goods & Defence", "market_cap": "Small Cap"},
    "PRINCEPIPE": {"industry": "Capital Goods & Defence", "market_cap": "Small Cap"},
    "CERA": {"industry": "Consumer Durables", "market_cap": "Small Cap"},
    "KAJARIACER": {"industry": "Consumer Durables", "market_cap": "Mid Cap"},
    "CENTURYPLY": {"industry": "Consumer Durables", "market_cap": "Small Cap"},
    "GREENPANEL": {"industry": "Consumer Durables", "market_cap": "Small Cap"},
    "AMBER": {"industry": "Consumer Durables", "market_cap": "Mid Cap"},
    "PGEL": {"industry": "Consumer Durables", "market_cap": "Mid Cap"},
    "EPL": {"industry": "Packaging", "market_cap": "Small Cap"},
    "UFLEX": {"industry": "Packaging", "market_cap": "Small Cap"},
    "JINDALPOLY": {"industry": "Packaging", "market_cap": "Small Cap"},
    "POLYMED": {"industry": "Healthcare & Pharma", "market_cap": "Mid Cap"},
    "ASTERDM": {"industry": "Healthcare & Pharma", "market_cap": "Mid Cap"},
    "KIMS": {"industry": "Healthcare & Pharma", "market_cap": "Mid Cap"},
    "RAINBOW": {"industry": "Healthcare & Pharma", "market_cap": "Small Cap"},
    "THYROCARE": {"industry": "Healthcare & Pharma", "market_cap": "Small Cap"},
    "NEULANDLAB": {"industry": "Healthcare & Pharma", "market_cap": "Small Cap"},
    "SUVENPHAR": {"industry": "Healthcare & Pharma", "market_cap": "Mid Cap"},
    "NATCOPHARM": {"industry": "Healthcare & Pharma", "market_cap": "Mid Cap"},
    "GLAND": {"industry": "Healthcare & Pharma", "market_cap": "Mid Cap"},
    "JBCHEPHARM": {"industry": "Healthcare & Pharma", "market_cap": "Mid Cap"},
    "ERIS": {"industry": "Healthcare & Pharma", "market_cap": "Small Cap"},
    "ALEMBICLTD": {"industry": "Healthcare & Pharma", "market_cap": "Small Cap"},
    "APLLTD": {"industry": "Healthcare & Pharma", "market_cap": "Mid Cap"},
    "WOCKPHARMA": {"industry": "Healthcare & Pharma", "market_cap": "Small Cap"},
    "STRIDES": {"industry": "Healthcare & Pharma", "market_cap": "Small Cap"},
    "STAR": {"industry": "Healthcare & Pharma", "market_cap": "Small Cap"},
    "MARKSANS": {"industry": "Healthcare & Pharma", "market_cap": "Small Cap"},
    "MOREPENLAB": {"industry": "Healthcare & Pharma", "market_cap": "Small Cap"},
    "WELSPUNLIV": {"industry": "Textiles & Apparel", "market_cap": "Small Cap"},
    "VARDHMAN": {"industry": "Textiles & Apparel", "market_cap": "Small Cap"},
    "VTL": {"industry": "Textiles & Apparel", "market_cap": "Small Cap"},
    "ARVIND": {"industry": "Textiles & Apparel", "market_cap": "Small Cap"},
    "RAYMOND": {"industry": "Textiles & Apparel", "market_cap": "Small Cap"},
    "ABFRL": {"industry": "Consumer Services & Retail", "market_cap": "Mid Cap"},
    "MANYAVAR": {"industry": "Consumer Services & Retail", "market_cap": "Mid Cap"},
    "VMART": {"industry": "Consumer Services & Retail", "market_cap": "Small Cap"},
    "SHOPPERS": {"industry": "Consumer Services & Retail", "market_cap": "Small Cap"},
    "EASEMYTRIP": {"industry": "Consumer Services & Retail", "market_cap": "Small Cap"},
    "IXIGO": {"industry": "Consumer Services & Retail", "market_cap": "Small Cap"},
    "LEMONTREE": {"industry": "Hotels & Hospitality", "market_cap": "Small Cap"},
    "CHALET": {"industry": "Hotels & Hospitality", "market_cap": "Mid Cap"},
    "EIHOTEL": {"industry": "Hotels & Hospitality", "market_cap": "Mid Cap"},
    "TAJGVK": {"industry": "Hotels & Hospitality", "market_cap": "Small Cap"},
    "DELTACORP": {"industry": "Hotels & Hospitality", "market_cap": "Small Cap"},
    "HDL": {"industry": "Consumer Services & Retail", "market_cap": "Small Cap"},
    "IRD": {"industry": "Financial Services", "market_cap": "Mid Cap"},
    "MOS": {"industry": "Logistics & Ports", "market_cap": "Small Cap"},
    "RCG": {"industry": "Financial Services", "market_cap": "Small Cap"},
    "ADROITIND": {"industry": "Information Technology", "market_cap": "Small Cap"},
    "GOLDBEES": {"industry": "ETFs & Index Funds", "market_cap": "Large Cap"},
    "NIFTYBEES": {"industry": "ETFs & Index Funds", "market_cap": "Large Cap"},
    "BANKBEES": {"industry": "ETFs & Index Funds", "market_cap": "Large Cap"},
    "SILVERBEES": {"industry": "ETFs & Index Funds", "market_cap": "Large Cap"},
    "ITBEES": {"industry": "ETFs & Index Funds", "market_cap": "Large Cap"},
    "JUNIORBEES": {"industry": "ETFs & Index Funds", "market_cap": "Large Cap"},
    "MID150BEES": {"industry": "ETFs & Index Funds", "market_cap": "Mid Cap"},
    "LIQUIDBEES": {"industry": "ETFs & Index Funds", "market_cap": "Large Cap"},
}

def _normalize_symbol_key(symbol):
    """Strip series/exchange suffixes like -EQ, .NS, .BO, BE, BZ to match canonical symbol."""
    s = str(symbol or "").strip().upper()
    s = re.sub(r"\.(NS|BO)$", "", s)
    s = re.sub(r"[\s\-_]+(EQ|BE|BZ|SM|ST|BL|IL)$", "", s)
    return s.strip()

def _load_company_classifications():
    merged = dict(_BUILTIN_CLASSIFICATIONS)
    candidates = [
        Path(__file__).with_name("company_classifications.json"),
        Path(os.environ.get("COMPANY_CLASSIFICATIONS_FILE", "")) if os.environ.get("COMPANY_CLASSIFICATIONS_FILE") else None,
    ]
    for candidate in candidates:
        if not candidate:
            continue
        try:
            payload = json.loads(candidate.read_text(encoding="utf-8"))
            if isinstance(payload, dict):
                for k, v in payload.items():
                    if isinstance(v, dict) and not str(k).startswith("_"):
                        key = str(k).strip().upper()
                        base = dict(merged.get(key, {}))
                        base.update({ik: iv for ik, iv in v.items() if iv not in (None, "", "Unclassified")})
                        merged[key] = base
        except Exception:
            pass
    return merged

COMPANY_CLASSIFICATIONS = _load_company_classifications()

def _classify_symbol_fast(symbol, allow_remote=False):
    """Resolve (industry, market_cap) from local classifications, optional remote lookup, defaulting to Unclassified."""
    raw_sym = str(symbol or "").strip().upper()
    norm_sym = _normalize_symbol_key(raw_sym)
    meta = COMPANY_CLASSIFICATIONS.get(raw_sym) or COMPANY_CLASSIFICATIONS.get(norm_sym) or {}
    ind = str(meta.get("industry") or "").strip()
    cap = str(meta.get("market_cap") or "").strip()
    if (not ind or not cap) and allow_remote and norm_sym:
        remote = _yahoo_symbol_metadata(norm_sym)
        if not ind:
            ind = str(remote.get("industry") or "").strip()
        if not cap:
            cap = str(remote.get("market_cap") or "").strip()
    if not ind:
        ind = "Unclassified"
    raw_cap = cap.title()
    if raw_cap in ("Large", "Largecap", "Large-Cap"):
        raw_cap = "Large Cap"
    elif raw_cap in ("Mid", "Midcap", "Mid-Cap"):
        raw_cap = "Mid Cap"
    elif raw_cap in ("Small", "Smallcap", "Small-Cap"):
        raw_cap = "Small Cap"
    cap = raw_cap if raw_cap in ("Large Cap", "Mid Cap", "Small Cap") else "Unclassified"
    return ind, cap


_YF_META_CACHE = {}
_YF_META_LOCK = threading.Lock()

def _cap_from_crore(crore):
    # AMFI-aligned thresholds (in ₹ Crores): Large Cap >= 28,000 Cr, Mid Cap >= 8,500 Cr, else Small Cap
    if crore >= 28000:
        return "Large Cap"
    if crore >= 8500:
        return "Mid Cap"
    return "Small Cap"

def _screener_symbol_metadata(symbol):
    """Fetch Sector/Industry and Market Cap (in ₹ Cr) from Screener.in for any unlisted/small-cap NSE/BSE stock."""
    clean_sym = re.sub(r"[^A-Za-z0-9]", "", _normalize_symbol_key(symbol))
    if not clean_sym:
        return {}
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    }
    res = {}
    for url in (
        f"https://www.screener.in/company/{clean_sym}/consolidated/",
        f"https://www.screener.in/company/{clean_sym}/",
    ):
        try:
            resp = requests.get(url, headers=headers, timeout=3)
            if resp.status_code != 200 or "<h1" not in resp.text:
                continue
            html = resp.text
            # 1. Extract Market Cap in ₹ Cr from top ratios
            mc_m = re.search(
                r'Market Cap.*?<span class="number">([\d,\.]+)</span>',
                html,
                re.S | re.I,
            )
            if mc_m:
                mc_cr = float(mc_m.group(1).replace(",", ""))
                if mc_cr > 0:
                    res["market_cap"] = _cap_from_crore(mc_cr)
            # 2. Extract Sector / Industry from Peers breadcrumb links
            peers_m = re.search(r'id="peers"[^>]*>.*?</section>', html, re.S | re.I)
            search_block = peers_m.group(0) if peers_m else html
            sector_links = re.findall(
                r'<a[^>]+href="/market/[^"]+"[^>]*>([^<]+)</a>',
                search_block,
                re.I,
            )
            cleaned_sectors = [
                re.sub(r"\s+", " ", s).strip()
                for s in sector_links
                if s and not re.search(r"BSE|NSE|Sensex|Nifty", s, re.I)
            ]
            if cleaned_sectors:
                res["industry"] = cleaned_sectors[0]
            if res.get("industry") and res.get("market_cap"):
                break
        except Exception:
            continue
    return res

def _yahoo_symbol_metadata(symbol):
    """Resolve NSE/BSE industry & market-cap metadata via Screener.in and Yahoo Finance."""
    raw_sym = str(symbol or '').strip().upper()
    norm_sym = _normalize_symbol_key(raw_sym)
    if not norm_sym or norm_sym in ('-', 'UNKNOWN', 'N/A'):
        return {}
    with _YF_META_LOCK:
        if norm_sym in _YF_META_CACHE:
            cached_val, cached_at = _YF_META_CACHE[norm_sym]
            ttl = 86400 if (cached_val.get('industry') and cached_val.get('market_cap')) else 900
            if time.time() - cached_at < ttl:
                return cached_val

    result = {}
    # 1. Try Screener.in first (most accurate for Indian NSE/BSE stocks, including small caps & BSE-only scrips)
    scr = _screener_symbol_metadata(norm_sym)
    if scr.get('industry'):
        result['industry'] = scr['industry']
    if scr.get('market_cap'):
        result['market_cap'] = scr['market_cap']

    # 2. If either field is still missing, try Yahoo Finance quoteSummary + quote + chart fallback
    if not result.get('industry') or not result.get('market_cap'):
        tickers = [raw_sym] if raw_sym.endswith(('.NS', '.BO')) else [norm_sym + '.NS', norm_sym + '.BO']
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124.0 Safari/537.36'}
        for ticker in tickers:
            try:
                url = 'https://query1.finance.yahoo.com/v10/finance/quoteSummary/' + quote(ticker, safe='')
                response = requests.get(url, params={'modules': 'assetProfile,price'}, headers=headers, timeout=3)
                if response.ok:
                    data = response.json().get('quoteSummary', {}).get('result') or []
                    if data:
                        profile = data[0].get('assetProfile') or {}
                        price = data[0].get('price') or {}
                        sector = profile.get('sector') or profile.get('industry')
                        if sector and not result.get('industry'):
                            result['industry'] = sector
                        mc = (price.get('marketCap') or {}).get('raw')
                        if isinstance(mc, (int, float)) and mc > 0 and not result.get('market_cap'):
                            result['market_cap'] = _cap_from_crore(float(mc) / 10000000.0)
                        if result.get('industry') and result.get('market_cap'):
                            break
            except Exception:
                pass
            if not result.get('market_cap'):
                try:
                    response = requests.get(
                        'https://query1.finance.yahoo.com/v7/finance/quote',
                        params={'symbols': ticker},
                        headers=headers,
                        timeout=3,
                    )
                    if response.ok:
                        q = (response.json().get('quoteResponse', {}).get('result') or [])
                        if q:
                            mc = q[0].get('marketCap')
                            if isinstance(mc, (int, float)) and mc > 0:
                                result['market_cap'] = _cap_from_crore(float(mc) / 10000000.0)
                except Exception:
                    pass
            if not result.get('market_cap'):
                try:
                    c_resp = requests.get(
                        'https://query1.finance.yahoo.com/v8/finance/chart/' + quote(ticker, safe=''),
                        params={'range': '1d', 'interval': '1d'},
                        headers=headers,
                        timeout=3,
                    )
                    if c_resp.ok:
                        c_res = (c_resp.json().get('chart', {}).get('result') or [])
                        if c_res:
                            meta_c = c_res[0].get('meta') or {}
                            mc = meta_c.get('marketCap')
                            if isinstance(mc, (int, float)) and mc > 0:
                                result['market_cap'] = _cap_from_crore(float(mc) / 10000000.0)
                except Exception:
                    pass

    with _YF_META_LOCK:
        _YF_META_CACHE[norm_sym] = (result, time.time())
    return result

def _resolve_symbols_metadata_parallel(symbols):
    """Fetch metadata for all uncached symbols concurrently instead of sequentially."""
    import concurrent.futures
    to_fetch = []
    for sym in set(symbols):
        norm = _normalize_symbol_key(sym)
        if not norm or norm in ('-', 'UNKNOWN', 'N/A'):
            continue
        meta = COMPANY_CLASSIFICATIONS.get(sym) or COMPANY_CLASSIFICATIONS.get(norm) or {}
        if meta.get("industry") and meta.get("market_cap"):
            continue
        with _YF_META_LOCK:
            if norm in _YF_META_CACHE:
                cached_val, cached_at = _YF_META_CACHE[norm]
                ttl = 86400 if (cached_val.get('industry') and cached_val.get('market_cap')) else 900
                if time.time() - cached_at < ttl:
                    continue
        to_fetch.append(norm)

    if not to_fetch:
        return

    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as executor:
        futures = [executor.submit(_yahoo_symbol_metadata, s) for s in to_fetch]
        concurrent.futures.wait(futures, timeout=7)



load_dotenv()

# ------------------------------------------------------------
# Database connection
# ------------------------------------------------------------
# Render/production can use the Supabase PostgreSQL pooler through
# DATABASE_URL. This avoids relying on the *.supabase.co REST hostname,
# which may be unavailable on some networks. Local development can still
# use SUPABASE_URL + SUPABASE_KEY when DATABASE_URL is not configured.
SUPABASE_URL = os.environ.get("SUPABASE_URL", "").strip()
SUPABASE_KEY = os.environ.get("SUPABASE_KEY", "").strip()
DATABASE_URL = os.environ.get("DATABASE_URL", "").strip()


class _DBResponse:
    def __init__(self, data=None, count=None):
        self.data = data or []
        self.count = count


# Keep this process below Supabase's session-pooler client limit.
_PG_POOL = None
_PG_POOL_LOCK = threading.Lock()


def _get_postgres_connection_pool(db_url):
    global _PG_POOL
    if _PG_POOL is None:
        with _PG_POOL_LOCK:
            if _PG_POOL is None:
                from psycopg2.pool import ThreadedConnectionPool
                _PG_POOL = ThreadedConnectionPool(
                    minconn=1,
                    maxconn=3,
                    dsn=db_url,
                    connect_timeout=10,
                )
    return _PG_POOL


class _PostgresQuery:
    """Small compatibility layer for the Supabase query calls used below."""

    def __init__(self, db_url, table):
        self.db_url = db_url
        self.table = table
        self._op = "select"
        self._columns = "*"
        self._filters = []
        self._params = []
        self._limit = None
        self._offset = None
        self._payload = None
        self._order_by = []


    def select(self, columns="*"):
        self._op = "select"
        self._columns = columns or "*"
        return self

    def ilike(self, column, value):
        self._filters.append(f'"{column}" ILIKE %s')
        self._params.append(value)
        return self

    def eq(self, column, value):
        self._filters.append(f'"{column}" = %s')
        self._params.append(value)
        return self

    def in_(self, column, values):
        vals = list(values or [])
        if not vals:
            self._filters.append("FALSE")
            return self
        self._filters.append(f'"{column}" IN ({", ".join(["%s"] * len(vals))})')
        self._params.extend(vals)
        return self

    def order(self, column, desc=False):
        # Match the Supabase/PostgREST .order(column, desc=True) interface.
        # Column names are validated and quoted before being added to SQL.
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", str(column)):
            raise ValueError("Invalid order column")
        direction = "DESC" if desc else "ASC"
        self._order_by.append(f'"{column}" {direction}')
        return self

    def limit(self, count):
        self._limit = int(count)
        self._offset = None
        return self

    def range(self, start, end):
        """PostgREST-compatible inclusive row range: start..end."""
        start = int(start)
        end = int(end)
        if start < 0 or end < start:
            raise ValueError("Invalid range: start must be >= 0 and end must be >= start")
        self._offset = start
        self._limit = end - start + 1
        return self

    def insert(self, payload):
        self._op = "insert"
        self._payload = payload
        return self

    def update(self, payload):
        self._op = "update"
        self._payload = payload or {}
        return self

    def delete(self):
        self._op = "delete"
        return self

    def _where_sql(self):
        if not self._filters:
            return ""
        return " WHERE " + " AND ".join(self._filters)

    def execute(self):
        try:
            import psycopg2
            from psycopg2.extras import RealDictCursor, execute_values
        except ImportError as exc:
            raise RuntimeError("psycopg2-binary is required for DATABASE_URL mode") from exc

        allowed_tables = {
            "admin_otp_codes", "admins", "aging", "aging_90days", "brk",
            "client_financial_details", "client_financial_details_ordered",
            "clients", "dormat", "holdings", "profit_milestone_log", "symbol_master", "trade_logs", "upi"
        }
        if self.table not in allowed_tables:
            raise RuntimeError(f"Unsupported table: {self.table}")

        pool = _get_postgres_connection_pool(self.db_url)
        con = pool.getconn()
        try:
            with con.cursor(cursor_factory=RealDictCursor) as cur:
                if self._op == "select":
                    sql = f"SELECT {self._columns} FROM \"{self.table}\"" + self._where_sql()
                    if self._order_by:
                        sql += " ORDER BY " + ", ".join(self._order_by)
                    params = list(self._params)
                    if self._limit is not None:
                        sql += " LIMIT %s"
                        params.append(self._limit)
                    if self._offset is not None:
                        sql += " OFFSET %s"
                        params.append(self._offset)
                    cur.execute(sql, params)
                    rows = [dict(r) for r in cur.fetchall()]
                    return _DBResponse(rows)

                if self._op == "insert":
                    rows = self._payload if isinstance(self._payload, list) else [self._payload]
                    if not rows:
                        return _DBResponse([])
                    columns = list(rows[0].keys())
                    if not all(set(r.keys()) == set(columns) for r in rows):
                        raise RuntimeError("Insert rows must use the same columns")
                    col_sql = ", ".join(f'"{c}"' for c in columns)
                    sql = f'INSERT INTO "{self.table}" ({col_sql}) VALUES %s RETURNING *'
                    values = [tuple(r.get(c) for c in columns) for r in rows]
                    execute_values(cur, sql, values)
                    data = [dict(r) for r in cur.fetchall()]
                    con.commit()
                    return _DBResponse(data)

                if self._op == "update":
                    if not self._payload:
                        return _DBResponse([])
                    assignments = []
                    params = []
                    for c, v in self._payload.items():
                        assignments.append(f'"{c}" = %s')
                        params.append(v)
                    sql = f'UPDATE "{self.table}" SET {", ".join(assignments)}' + self._where_sql() + " RETURNING *"
                    params.extend(self._params)
                    cur.execute(sql, params)
                    data = [dict(r) for r in cur.fetchall()]
                    con.commit()
                    return _DBResponse(data)

                if self._op == "delete":
                    sql = f'DELETE FROM "{self.table}"' + self._where_sql() + " RETURNING *"
                    cur.execute(sql, list(self._params))
                    data = [dict(r) for r in cur.fetchall()]
                    con.commit()
                    return _DBResponse(data)

                raise RuntimeError(f"Unsupported operation: {self._op}")
        finally:
            # Ensure no open/failed transaction is retained by the pool.
            try:
                con.rollback()
            except Exception:
                pass
            # Return the connection to the bounded pool instead of opening and
            # closing a new session for every small query.
            pool.putconn(con)


class _PostgresClient:
    def __init__(self, db_url):
        self.db_url = db_url

    def table(self, table):
        return _PostgresQuery(self.db_url, table)


supabase = None
supabase_config_error = None
if DATABASE_URL:
    supabase = _PostgresClient(DATABASE_URL)
    print("Database mode: PostgreSQL DATABASE_URL")
elif SUPABASE_URL and SUPABASE_KEY:
    try:
        supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
        print("Database mode: Supabase Data API")
    except Exception as exc:
        supabase_config_error = f"Supabase configuration error: {exc}"
else:
    supabase_config_error = "Configure DATABASE_URL, or both SUPABASE_URL and SUPABASE_KEY, in the Render environment."

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "lms-local-test-secret")

last_trade_rows = []
last_upload_info = None

PRODUCT_MAP_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "holding_products.json")


def _load_product_map():
    try:
        with open(PRODUCT_MAP_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _save_product_map(data):
    try:
        tmp = PRODUCT_MAP_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        os.replace(tmp, PRODUCT_MAP_FILE)
    except Exception as exc:
        print("Product map save warning:", exc)


def _product_for_holding(h):
    product_map = _load_product_map()
    keys = [
        str(h.get("id") or "").strip(),
        "P:" + str(h.get("portfolio_id") or "").strip(),
    ]
    for key in keys:
        if key and key not in ("", "P:") and key in product_map:
            return str(product_map.get(key) or "").strip().upper() or "-"
    # Safe fallback when no separate Product has been recorded.
    return str(h.get("product") or "NORMAL").strip().upper() or "NORMAL"

# Supervisor accounts requested for the LMS local/admin portal.
# Password for each supervisor is the same as the Supervisor ID.
# Access is deliberately scoped by Client ID so one supervisor cannot view
# another supervisor's clients.
MAIN_ADMIN_ID = "admin"
MAIN_ADMIN_PASSWORD = "trishika123aditya"

MAIN_ADMIN_ACCOUNT = {
    "password": MAIN_ADMIN_PASSWORD,
    "name": "Main Admin",
    "prefixes": [],
    "exact": [],
    "can_manage": True,
    "can_upload": True,
    "is_main_admin": True,
}

SUPERVISOR_ACCOUNTS = {
    "12": {
        "password": "trishika123aditya",
        "name": "12 Supervisor",
        "prefixes": ["12", "10"],
        "exact": [],
        "can_manage": True,
        "can_upload": True,
    },
    "1201": {
        "password": "1201",
        "name": "1201 Supervisor",
        "prefixes": [],
        "exact": ["1201R555", "10S01"],
        "can_manage": True,
        "can_upload": True,
    },
    "13": {
        "password": "lk123",
        "name": "13 Supervisor",
        "prefixes": ["13"],
        "exact": [],
        "can_manage": True,
        "can_upload": True,
    },
    "1304": {
        "password": "lk123",
        "name": "1304 Supervisor",
        "prefixes": ["1304"],
        "exact": ["130100002", "130100030"],
        "can_manage": True,
        "can_upload": True,
    },
    "1309": {
        "password": "1309",
        "name": "1309 Supervisor",
        "prefixes": [],
        "exact": ["130900004", "12015335", "12011957"],
        "can_manage": True,
        "can_upload": True,
    },
    "1312": {
        "password": "1312",
        "name": "1312 Supervisor",
        "prefixes": ["1312"],
        "exact": [],
        "can_manage": True,
        "can_upload": True,
    },
    "1313": {
        "password": "1313",
        "name": "1313 Supervisor",
        "prefixes": ["1313"],
        "exact": [],
        "can_manage": True,
        "can_upload": True,
    },
    "d03": {
        "password": "d03",
        "name": "d03 Supervisor",
        "prefixes": [],
        "exact": ["1201w99", "1201r04"],
        "can_manage": True,
        "can_upload": True,
    },
    "ps88": {
        "password": "ps88",
        "name": "ps88 Supervisor",
        "prefixes": [],
        "exact": ["1201p88", "1201ps88", "1201s88", "1201p888"],
        "can_manage": True,
        "can_upload": True,
    },
    "1206": {
        "password": "1206",
        "name": "1206 Supervisor",
        "prefixes": [],
        "exact": ["1206d01", "1206d09"],
        "can_manage": True,
        "can_upload": True,
    },
}


def _get_supervisor(supervisor_id):
    key = str(supervisor_id or "").strip()
    if key == MAIN_ADMIN_ID:
        return MAIN_ADMIN_ACCOUNT
    return SUPERVISOR_ACCOUNTS.get(key)


def _supervisor_can_view(supervisor_id, client_id):
    account = _get_supervisor(supervisor_id)
    if not account:
        return False
    if str(supervisor_id or "").strip() == MAIN_ADMIN_ID:
        return True
    cid = str(client_id or "").strip()
    if str(supervisor_id or "").strip().lower() == "d03":
        return cid.lower() in {"1201w99", "1201r04"}
    if str(supervisor_id or "").strip().lower() == "ps88":
        return cid.lower() in {str(x).lower() for x in account["exact"]}
    if str(supervisor_id or "").strip().lower() == "1206":
        return cid.lower() in {str(x).lower() for x in account["exact"]}
    if cid in account["exact"]:
        return True
    return any(cid.startswith(prefix) for prefix in account["prefixes"])


def _filter_supervisor_clients(supervisor_id, clients):
    return [c for c in clients if _supervisor_can_view(supervisor_id, c.get("client_id"))]


def _filter_supervisor_holdings(supervisor_id, holdings):
    return [h for h in holdings if _supervisor_can_view(supervisor_id, h.get("client_id"))]


def _require_supervisor(can_manage=False):
    """Require an authenticated admin/supervisor.

    API endpoints MUST return JSON on authentication failure.  Returning the
    normal HTML login redirect from an /api/* endpoint causes browser code
    using response.json() to fail with: Unexpected token '<'.
    """
    supervisor_id = session.get("supervisor_id")
    account = _get_supervisor(supervisor_id)
    if not account:
        if request.path.startswith("/api/"):
            return None, (jsonify({
                "success": False,
                "message": "Login required.",
                "error": "AUTH_REQUIRED"
            }), 401)
        return None, redirect(url_for("login"))
    if can_manage and not account.get("can_manage"):
        return None, (jsonify({
            "success": False,
            "message": "This supervisor has view-only access.",
            "error": "VIEW_ONLY"
        }), 403)
    return account, None


def _require_owner_or_supervisor(client_id=None, can_manage=True):
    """Authorize portfolio mutations for either an admin/supervisor or the logged-in client.

    A client may only mutate holdings belonging to that exact client account.
    A supervisor is restricted by its normal client scope.
    """
    if session.get("supervisor_id"):
        account, error = _require_supervisor(can_manage=can_manage)
        return ("supervisor", account, error)

    session_client = str(session.get("client_id") or "").strip()
    if not session_client:
        return None, None, (jsonify({"success": False, "message": "Login required."}), 401)
    if client_id is not None and str(client_id).strip().lower() != session_client.lower():
        return None, None, (jsonify({"success": False, "message": "You can only manage your own portfolio."}), 403)
    if supabase is None:
        return None, None, (jsonify({"success": False, "message": supabase_config_error}), 500)
    return ("client", {"client_id": session_client, "can_manage": True}, None)


def _clean_number(value, default=0.0):
    try:
        if pd.isna(value):
            return float(default)
        return float(value)
    except Exception:
        return float(default)


def _clean_client_id(value):
    if pd.isna(value):
        return ""
    text = str(value).strip()
    if re.fullmatch(r"\d+\.0", text):
        text = text[:-2]
    return text


def _clean_trade_date(value):
    """Normalize Daily Trade Report Date to ISO YYYY-MM-DD for Supabase DATE."""
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    try:
        parsed = pd.to_datetime(value, errors="coerce")
    except Exception:
        return None
    if pd.isna(parsed):
        return None
    return parsed.date().isoformat()


def _is_fno(symbol, product):
    s = str(symbol or "").upper().strip()
    p = str(product or "").upper().strip()
    fno_names = ("NIFTY", "BANKNIFTY", "FINNIFTY", "MIDCPNIFTY", "SENSEX", "BANKEX")
    fno_product_words = ("F&O", "FNO", "FO", "NFO", "FUT", "FUTURE", "OPT", "OPTION", "NRML")
    return any(name in s for name in fno_names) or any(word in p for word in fno_product_words)


def _require_db():
    if supabase is None:
        return jsonify({"success": False, "message": supabase_config_error}), 500
    return None


def _load_all_clients():
    clients = []
    page_size = 1000
    start = 0
    while True:
        result = (supabase.table("clients")
                  .select("client_id,client_name,mobile,email,dob,password_hash,status")
                  .range(start, start + page_size - 1).execute())
        page = result.data or []
        clients.extend(page)
        if len(page) < page_size:
            break
        start += page_size
    return clients


def _load_daily_client_map(client_ids):
    """Load only Client IDs needed by the Daily Trade Report upload.

    The normal _load_all_clients() function is intentionally kept unchanged
    because other admin/client pages need the full client records.
    Daily Trade Report validation only needs the canonical Client ID, so
    querying just the IDs keeps the upload lightweight.
    """
    client_map = {}
    wanted = sorted({str(cid or "").strip() for cid in client_ids if str(cid or "").strip()})
    for cid in wanted:
        result = (
            supabase.table("clients")
            .select("client_id")
            .ilike("client_id", cid)
            .limit(1)
            .execute()
        )
        for row in (result.data or []):
            canonical = str(row.get("client_id") or "").strip()
            if canonical:
                client_map[canonical.lower()] = canonical
                break
    return client_map


def _load_all_holdings():
    rows_db = []
    page_size = 1000
    start = 0
    while True:
        result = (supabase.table("holdings").select("*")
                  .range(start, start + page_size - 1).execute())
        page = result.data or []
        rows_db.extend(page)
        if len(page) < page_size:
            break
        start += page_size

    rows = []
    for h in rows_db:
        qty = _clean_number(h.get("quantity"))
        buy_price = _clean_number(h.get("buy_price"))
        ltp = _clean_number(h.get("ltp"), buy_price)
        market_value = qty * ltp
        mtm = (ltp - buy_price) * qty
        rows.append({
            "id": h.get("id"),
            "portfolio_id": h.get("portfolio_id"),
            "client_id": h.get("client_id"),
            "symbol": h.get("symbol"),
            "trade_date": h.get("trade_date"),
            "product": _product_for_holding(h),
            "exchange": h.get("exchange") or "-",
            "qty": qty,
            "buy_price": buy_price,
            "ltp": ltp,
            "market_value": market_value,
            "mtm": mtm,
            "industry": (h.get("industry") if h.get("industry") not in (None, "", "Unclassified") else _classify_symbol_fast(h.get("symbol"))[0]),
            "market_cap": (h.get("market_cap") if h.get("market_cap") not in (None, "", "Unclassified") else _classify_symbol_fast(h.get("symbol"))[1]),
            # Persisted Admin Hide flag from public.holdings.hide.
            "hide": h.get("hide"),
        })
    rows.sort(key=lambda x: x["mtm"], reverse=True)
    return rows


def _load_all_client_financial_details():
    rows_db = []
    page_size = 1000
    start = 0
    while True:
        result = (
            supabase.table("client_financial_details")
            .select("*")
            .order("id", desc=True)
            .range(start, start + page_size - 1)
            .execute()
        )
        page = result.data or []
        rows_db.extend(page)
        if len(page) < page_size:
            break
        start += page_size
    return rows_db


@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("index.html")
    user_id = (request.form.get("userid") or request.form.get("client_id") or "").strip()
    password = (request.form.get("password") or "").strip()
    if not user_id or not password:
        return render_template("index.html", error="Please enter ID and Password.")

    # Main Admin is a local application account and is checked first.
    # This keeps Main Admin login independent of the clients table.
    if user_id.lower() == MAIN_ADMIN_ID.lower() and password == MAIN_ADMIN_PASSWORD:
        session.clear()
        session["supervisor_id"] = MAIN_ADMIN_ID
        session["supervisor_name"] = MAIN_ADMIN_ACCOUNT["name"]
        session["is_main_admin"] = True
        return redirect(url_for("admin_portfolio"))

    # Supervisor/Admin login.
    supervisor = _get_supervisor(user_id)
    if supervisor and supervisor.get("password", "").lower() == password.lower():
        session.clear()
        session["supervisor_id"] = user_id
        session["supervisor_name"] = supervisor.get("name")
        session["is_main_admin"] = False
        return redirect(url_for("admin_portfolio"))

    if supabase is None:
        return render_template("index.html", error=supabase_config_error)

    try:
        result = (supabase.table("clients").select("client_id,password_hash,status")
                  .ilike("client_id", user_id).limit(1).execute())
        if not result.data:
            return render_template("index.html", error="Invalid Client/Supervisor ID or Password.")
        client = result.data[0]
        status = str(client.get("status") or "").lower()
        stored_password = str(client.get("password_hash") or "")
        if status and status != "active":
            return render_template("index.html", error="This account is not active.")
        if stored_password.lower() != password.lower():
            return render_template("index.html", error="Invalid Client/Supervisor ID or Password.")
        session.clear()
        session["client_id"] = client.get("client_id")
        # A client whose password is still the default Client ID must change it
        # before accessing the portfolio. This also applies after Admin Reset Password.
        session["password_change_required"] = (
            stored_password.lower() == str(client.get("client_id") or "").strip().lower()
        )
        return redirect(url_for("client_portfolio"))
    except Exception as exc:
        return render_template("index.html", error=f"Login error: {exc}")


@app.route("/client")
def client_portfolio():
    if supabase is None:
        return render_template("index.html", error=supabase_config_error)
    client_id = session.get("client_id")
    if not client_id or session.get("supervisor_id"):
        return redirect(url_for("login"))
    if session.get("password_change_required"):
        return redirect(url_for("change_password"))
    try:
        cr = (supabase.table("clients").select("client_id,client_name,mobile,email,dob,status")
              .ilike("client_id", client_id).limit(1).execute())
        if not cr.data:
            session.clear()
            return redirect(url_for("login"))
        client = cr.data[0]
        if str(client.get("status") or "").lower() not in ("", "active"):
            session.clear()
            return redirect(url_for("login"))
        result = supabase.table("holdings").select("*").ilike("client_id", client_id).execute()
        holdings = []
        for h in (result.data or []):
            qty = _clean_number(h.get("quantity"))
            buy_price = _clean_number(h.get("buy_price"))
            ltp = _clean_number(h.get("ltp"), buy_price)
            holdings.append({
                "id": h.get("id"), "portfolio_id": h.get("portfolio_id"),
                "symbol": h.get("symbol"), "trade_date": h.get("trade_date"),
                "product": _product_for_holding(h), "exchange": h.get("exchange") or "-",
                "qty": qty, "buy_price": buy_price, "ltp": ltp,
                "market_value": qty * ltp, "mtm": (ltp - buy_price) * qty
            })
        holdings.sort(key=lambda x: x["mtm"], reverse=True)
        total_investment = sum(h["qty"] * h["buy_price"] for h in holdings)
        current_value = sum(h["market_value"] for h in holdings)
        overall_mtm = sum(h["mtm"] for h in holdings)
        return render_template("client_portfolio.html", client=client, holdings=holdings,
                               total_investment=total_investment, current_value=current_value,
                               overall_mtm=overall_mtm)
    except Exception as exc:
        return f"Client data error: {exc}", 500


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/admin")
def admin_portfolio():
    if supabase is None:
        return render_template("index.html", error=supabase_config_error)
    supervisor_id = session.get("supervisor_id")
    account = _get_supervisor(supervisor_id)
    if not account:
        return redirect(url_for("login"))
    try:
        clients = _filter_supervisor_clients(supervisor_id, _load_all_clients())
        holdings = _filter_supervisor_holdings(supervisor_id, _load_all_holdings())
        # Render the existing desktop Admin page without changing its template,
        # portfolio data, API calls, or any mobile routes. The small script below
        # only limits desktop row selection to 11 rows.
        all_financial_details = _load_all_client_financial_details()
        client_financial_details = [
            row for row in all_financial_details
            if _supervisor_can_view(supervisor_id, row.get("client_id"))
        ]
        admin_html = render_template(
            "admin.html",
            clients=clients,
            holdings=holdings,
            client_financial_details=client_financial_details,
            supervisor_id=supervisor_id,
            supervisor_name=account.get("name"),
            can_manage=account.get("can_manage", False),
            can_upload=account.get("can_upload", False),
            is_main_admin=bool(account.get("is_main_admin", False)),
        )

        selection_limit_script = r"""
<script id="admin-header-select-first-11">
(function () {
    "use strict";

    const MAX_HEADER_SELECTED_ROWS = 11;

    function getAdminTable() {
        return Array.from(document.querySelectorAll("table")).find(function (table) {
            return table.querySelector("thead input[type='checkbox']") &&
                   table.querySelector("tbody input[type='checkbox']");
        }) || null;
    }

    // This is intentionally limited to the header checkbox only.
    // Individual row checkboxes and the separate SELECT ALL ROWS button
    // retain their original behaviour.
    document.addEventListener("change", function (event) {
        const table = getAdminTable();
        const master = event.target;

        if (!table || !master ||
            !master.matches("thead input[type='checkbox']") ||
            !table.contains(master) ||
            !master.checked) {
            return;
        }

        // Wait until the existing Admin header-checkbox handler completes
        // its normal select-all operation, then leave only the first 11
        // visible portfolio rows selected.
        window.setTimeout(function () {
            const rowCheckboxes = Array.from(
                table.querySelectorAll("tbody input[type='checkbox']")
            ).filter(function (checkbox) {
                return !checkbox.disabled &&
                       checkbox.closest("tr") &&
                       checkbox.closest("tr").getClientRects().length > 0;
            });

            rowCheckboxes.forEach(function (checkbox, index) {
                const shouldBeChecked = index < MAX_HEADER_SELECTED_ROWS;

                if (checkbox.checked !== shouldBeChecked) {
                    checkbox.checked = shouldBeChecked;
                    checkbox.dispatchEvent(new Event("change", { bubbles: true }));
                }
            });

            // Keep the master checkbox checked to reflect the header
            // bulk-selection action; do not modify any other controls.
            master.checked = true;
            master.indeterminate = false;
        }, 0);
    }, false);
})();
</script>
"""
        desktop_analytics_script = r"""
<script id="desktop-trade-recency-analytics">
(function(){
  'use strict';
  if (window.__lmsDesktopAnalyticsInstalled) return;
  window.__lmsDesktopAnalyticsInstalled = true;
  const css = `
  #lms-recency-bar{display:flex;gap:7px;flex-wrap:wrap;align-items:center;margin:8px 0 12px;padding:7px 9px;background:#f7faff;border:1px solid #d8e5f5;border-radius:9px}
  #lms-recency-bar button{border:1px solid #c9d9ef;background:#eaf2fc;color:#07377b;border-radius:6px;padding:7px 12px;font-size:12px;font-weight:800;cursor:pointer;white-space:nowrap;min-width:88px}
  #lms-recency-bar button.active{background:#0b55b5;color:#ffffff;border-color:#0b55b5;box-shadow:0 0 0 2px rgba(11,85,181,.18) inset}
  #lms-recency-note{font-size:11px;color:#637895;margin-left:4px}
  #lms-overlay{position:fixed;inset:0;background:rgba(5,24,54,.42);z-index:99998;display:none}
  #lms-drawer{position:fixed;right:0;top:0;height:100vh;width:min(1060px,96vw);background:#f5f8fd;z-index:99999;box-shadow:-8px 0 30px #001b4433;display:none;overflow:auto;padding:18px}
  #lms-drawer h2{margin:0;color:#07377b;font-size:19px}#lms-drawer .lms-head{display:flex;align-items:center;justify-content:space-between;margin-bottom:12px}
  #lms-drawer .lms-close{border:0;background:#dce8f7;border-radius:7px;padding:8px 12px;font-weight:800;cursor:pointer;color:#07377b}
  .lms-drawer-card{border:1px solid #d8e4f0;border-radius:12px;background:#fbfdff;padding:14px}
  .lms-status-banner{display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap;margin-bottom:12px}
  .lms-status-left{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
  .lms-status-left strong{color:#052d70;font-size:16px}
  .lms-badge-profit{background:#128a43;color:#fff;border-radius:7px;padding:6px 11px;font-size:11px;font-weight:900;display:inline-block}
  .lms-badge-loss{background:#d62828;color:#fff;border-radius:7px;padding:6px 11px;font-size:11px;font-weight:900;display:inline-block}
  .lms-badge-date{background:#edf4fd;color:#052d70;border:1px solid #cfdeed;padding:6px 11px;border-radius:999px;font-size:12px;font-weight:800}
  .lms-metrics-7{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:7px;margin-bottom:12px;align-items:stretch}
  .lms-kpi-box{background:#fff;border:1px solid #d8e4f0;border-radius:8px;padding:7px 8px;min-width:0;display:flex;flex-direction:column;justify-content:center}
  .lms-kpi-box small{display:block;color:#60748a;font-size:9px;font-weight:800;letter-spacing:.2px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
  .lms-kpi-box strong{display:block;margin-top:3px;color:#052d70;font-size:13px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
  #lms-charts{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;align-items:stretch}
  #lms-charts-bottom{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;align-items:stretch;margin-top:10px}
  .lms-chart{background:#fff;border:1px solid #d8e4f0;border-radius:10px;padding:11px;min-width:0}
  .lms-chart h3{font-size:12px;margin:0 0 8px;color:#052d70;min-height:28px}
  .lms-svg-wrap{width:100%;display:flex;justify-content:center;align-items:center;min-height:250px}
  .lms-svg-wrap svg{width:100%;max-width:100%;height:250px;display:block;overflow:visible}
  .lms-legend{display:flex;flex-direction:column;gap:5px;max-height:175px;overflow:auto;margin-top:4px}
  .lms-legend-row{display:grid;grid-template-columns:11px minmax(0,1fr) auto;gap:6px;align-items:center;font-size:10px;color:#344b64}
  .lms-legend-dot{width:10px;height:10px;border-radius:3px;display:inline-block;flex-shrink:0}
  .lms-legend-name{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-weight:700}
  .lms-legend-val{font-weight:800;color:#1c3551;white-space:nowrap}
  .lms-empty{padding:18px 10px;text-align:center;color:#667b91;font-size:12px;background:#fff;border:1px dashed #cbd9e8;border-radius:8px;width:100%}
  #lms-disclaimer{font-size:10px;color:#6a7f94;margin-top:10px;line-height:1.45}
  @media(max-width:960px){.lms-metrics-7{grid-template-columns:repeat(4,minmax(0,1fr))}#lms-charts,#lms-charts-bottom{grid-template-columns:1fr}}
  @media(max-width:640px){.lms-metrics-7{grid-template-columns:repeat(2,minmax(0,1fr))}#lms-drawer{width:100vw;padding:12px}}
  `;
  const style=document.createElement('style');style.textContent=css;document.head.appendChild(style);
  const overlay=document.createElement('div');overlay.id='lms-overlay';document.body.appendChild(overlay);
  const drawer=document.createElement('aside');drawer.id='lms-drawer';drawer.innerHTML=`<div class="lms-head"><h2 id="lms-title">Client Analytics</h2><button class="lms-close" id="lms-close">CLOSE ✕</button></div><div id="lms-content">Loading…</div>`;document.body.appendChild(drawer);
  const close=()=>{drawer.style.display='none';overlay.style.display='none'};
  document.getElementById('lms-close').onclick=close;overlay.onclick=close;
  const palette=['#0b55b5','#16a05a','#e0a400','#8b5cf6','#e05d44','#0891b2','#64748b','#db2777','#65a30d','#7c3aed','#b45309','#0f766e'];
  const moneyShort=v=>'₹'+Math.abs(Number(v||0)).toLocaleString('en-IN',{minimumFractionDigits:0,maximumFractionDigits:0});
  const moneyExact=v=>'₹'+Math.abs(Number(v||0)).toLocaleString('en-IN',{minimumFractionDigits:2,maximumFractionDigits:2});
  const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  function open(html,title){document.getElementById('lms-title').textContent=title;document.getElementById('lms-content').innerHTML=html;overlay.style.display='block';drawer.style.display='block'}

  function renderSvgDonut(chartId,legendId,items,kind){
    const host=document.getElementById(chartId);
    const legend=document.getElementById(legendId);
    if(!host||!legend) return;
    const clean=(items||[]).filter(x=>Math.abs(Number(x.value||0))>0);
    const absTotal=clean.reduce((a,x)=>a+Math.abs(Number(x.value||0)),0);
    if(!clean.length || absTotal<=0){
      host.innerHTML='<div class="lms-empty">No data available.</div>';
      legend.innerHTML='<div class="lms-empty">No data available.</div>';
      return;
    }
    const W=340,H=250,cx=170,cy=125,rOut=88,rIn=50;
    let start=-Math.PI/2,slices='',labels='';
    clean.forEach((item,i)=>{
      const rawVal=Number(item.value||0);
      const absVal=Math.abs(rawVal);
      const pct=(absVal/absTotal)*100;
      const sweep=(absVal/absTotal)*Math.PI*2;
      const end=start+sweep;
      const mid=start+sweep/2;
      const color=kind==='profit'?'#16a05a':(kind==='loss'?'#d62828':palette[i%palette.length]);
      const x1=cx+rOut*Math.cos(start),y1=cy+rOut*Math.sin(start);
      const x2=cx+rOut*Math.cos(end),y2=cy+rOut*Math.sin(end);
      const x3=cx+rIn*Math.cos(end),y3=cy+rIn*Math.sin(end);
      const x4=cx+rIn*Math.cos(start),y4=cy+rIn*Math.sin(start);
      const large=sweep>Math.PI?1:0;
      const d=clean.length===1
        ? `M ${cx} ${cy-rOut} A ${rOut} ${rOut} 0 1 1 ${cx-0.01} ${cy-rOut} L ${cx-0.01} ${cy-rIn} A ${rIn} ${rIn} 0 1 0 ${cx} ${cy-rIn} Z`
        : `M ${x1.toFixed(2)} ${y1.toFixed(2)} A ${rOut} ${rOut} 0 ${large} 1 ${x2.toFixed(2)} ${y2.toFixed(2)} L ${x3.toFixed(2)} ${y3.toFixed(2)} A ${rIn} ${rIn} 0 ${large} 0 ${x4.toFixed(2)} ${y4.toFixed(2)} Z`;
      const sign=kind==='profit'?'+':(kind==='loss'?'−':'');
      slices+=`<path d="${d}" fill="${color}" stroke="#ffffff" stroke-width="1.6"><title>${esc(item.name)}: ${sign}${moneyExact(rawVal)} (${pct.toFixed(1)}%)</title></path>`;
      if(pct>=4.5){
        const lx1=cx+(rOut+2)*Math.cos(mid),ly1=cy+(rOut+2)*Math.sin(mid);
        const lx2=cx+(rOut+12)*Math.cos(mid),ly2=cy+(rOut+12)*Math.sin(mid);
        const isRight=Math.cos(mid)>=0;
        const lx3=lx2+(isRight?11:-11);
        const anchor=isRight?'start':'end';
        const tx=lx3+(isRight?3:-3);
        labels+=`<polyline points="${lx1.toFixed(1)},${ly1.toFixed(1)} ${lx2.toFixed(1)},${ly2.toFixed(1)} ${lx3.toFixed(1)},${ly2.toFixed(1)}" fill="none" stroke="${color}" stroke-width="1.3"/>
          <text x="${tx.toFixed(1)}" y="${(ly2-1.5).toFixed(1)}" text-anchor="${anchor}" font-size="10.5" font-weight="800" fill="#0f172a">${pct.toFixed(1)}%</text>
          <text x="${tx.toFixed(1)}" y="${(ly2+9.5).toFixed(1)}" text-anchor="${anchor}" font-size="9.5" font-weight="700" fill="#475569">${sign}${moneyShort(rawVal)}</text>`;
      }
      start=end;
    });
    const centerLabel=kind==='investment'?'Total':'Net P/L';
    const centerSign=kind==='profit'?'+':(kind==='loss'?'−':'');
    host.innerHTML=`<svg viewBox="0 0 ${W} ${H}">${slices}${labels}<text x="${cx}" y="${cy-4}" text-anchor="middle" font-size="10.5" font-weight="700" fill="#64748b">${centerLabel}</text><text x="${cx}" y="${cy+13}" text-anchor="middle" font-size="12.5" font-weight="800" fill="#052d70">${centerSign}${moneyShort(absTotal)}</text></svg>`;
    legend.innerHTML=clean.map((item,i)=>{
      const rawVal=Number(item.value||0);
      const pct=((Math.abs(rawVal)/absTotal)*100).toFixed(1);
      const color=kind==='profit'?'#16a05a':(kind==='loss'?'#d62828':palette[i%palette.length]);
      const sign=kind==='profit'?'+':(kind==='loss'?'−':'');
      return `<div class="lms-legend-row"><span class="lms-legend-dot" style="background:${color}"></span><span class="lms-legend-name" title="${esc(item.name)}">${esc(item.name)}</span><span class="lms-legend-val">${sign}${moneyExact(rawVal)} (${pct}%)</span></div>`;
    }).join('');
  }

  async function showClient(cid){
    open('<p>Loading client portfolio analytics…</p>','Client '+cid+' — Portfolio Analytics');
    try{
      const r=await fetch('/api/admin/client-analytics/'+encodeURIComponent(cid),{credentials:'same-origin',cache:'no-store'});
      const d=await r.json();
      if(!r.ok||!d.success)throw new Error(d.message||'Analytics unavailable');
      const companies=d.companies||[];
      const totalInv=Number(d.total_invested||0);
      const totalPnl=Number(d.total_pnl||0);
      const td=d.trading_days||{};
      const profitList=companies.filter(x=>Number(x.pnl||0)>0).sort((a,b)=>Number(b.pnl)-Number(a.pnl)).map(x=>({name:x.name,value:Number(x.pnl)}));
      const lossList=companies.filter(x=>Number(x.pnl||0)<0).sort((a,b)=>Number(a.pnl)-Number(b.pnl)).map(x=>({name:x.name,value:Math.abs(Number(x.pnl))}));
      const invList=companies.slice().sort((a,b)=>Number(b.invested||0)-Number(a.invested||0)).map(x=>({name:x.name,value:Number(x.invested||0)}));
      const indList=(d.industries||[]).slice().sort((a,b)=>Number(b.invested||0)-Number(a.invested||0)).map(x=>({name:x.name,value:Number(x.invested||0)}));
      const capOrder={'Large Cap':1,'Mid Cap':2,'Small Cap':3,'Unclassified':4};
      const capList=(d.market_caps||[]).slice().sort((a,b)=>(capOrder[a.name]||99)-(capOrder[b.name]||99)||Number(b.invested||0)-Number(a.invested||0)).map(x=>({name:x.name,value:Number(x.invested||0)}));
      const profitSum=profitList.reduce((s,x)=>s+x.value,0);
      const lossSum=lossList.reduce((s,x)=>s+x.value,0);
      let lastTradeText='Last trade: '+(d.last_trade_date||'—');
      if(d.last_trade_date){
        const dt=new Date(d.last_trade_date+'T00:00:00');
        const today=new Date();today.setHours(0,0,0,0);
        if(!Number.isNaN(dt.getTime())){
          const diff=Math.max(0,Math.floor((today-dt)/86400000));
          lastTradeText='Last trade: '+d.last_trade_date+' ('+diff+' days ago)';
        }
      }
      document.getElementById('lms-content').innerHTML=`
        <div class="lms-drawer-card">
          <div class="lms-status-banner">
            <div class="lms-status-left">
              <strong>Client: ${esc(cid)}</strong>
              <span class="lms-badge-profit">Current Profit: +${moneyExact(profitSum)}</span>
              <span class="lms-badge-loss">Current Loss: −${moneyExact(lossSum)}</span>
            </div>
            <span class="lms-badge-date">${esc(lastTradeText)}</span>
          </div>
          <div class="lms-metrics-7">
            <div class="lms-kpi-box"><small>TOTAL INVESTMENT</small><strong>${moneyExact(totalInv)}</strong></div>
            <div class="lms-kpi-box"><small>UNREALIZED PROFIT / LOSS</small><strong style="color:${totalPnl>=0?'#128a43':'#d62828'}">${totalPnl>=0?'+':'−'}${moneyExact(totalPnl)}</strong></div>
            <div class="lms-kpi-box"><small>COMPANIES HELD</small><strong>${companies.length}</strong></div>
            <div class="lms-kpi-box"><small>THIS WEEK</small><strong>${td.week??0} days</strong></div>
            <div class="lms-kpi-box"><small>THIS MONTH</small><strong>${td.month??0} days</strong></div>
            <div class="lms-kpi-box"><small>THIS QUARTER</small><strong>${td.quarter??0} days</strong></div>
            <div class="lms-kpi-box"><small>FINANCIAL YEAR</small><strong>${td.financial_year??0} days</strong></div>
          </div>
          <div id="lms-charts">
            <section class="lms-chart"><h3>1. Investment by Company</h3><div class="lms-svg-wrap" id="lms-company-chart"></div><div class="lms-legend" id="lms-company-legend"></div></section>
            <section class="lms-chart"><h3>2. Profit by Company</h3><div class="lms-svg-wrap" id="lms-profit-chart"></div><div class="lms-legend" id="lms-profit-legend"></div></section>
            <section class="lms-chart"><h3>3. Loss by Company</h3><div class="lms-svg-wrap" id="lms-loss-chart"></div><div class="lms-legend" id="lms-loss-legend"></div></section>
          </div>
          <div id="lms-charts-bottom">
            <section class="lms-chart"><h3>4. Investment by Industry</h3><div class="lms-svg-wrap" id="lms-industry-chart"></div><div class="lms-legend" id="lms-industry-legend"></div></section>
            <section class="lms-chart"><h3>5. Investment by Market Cap (Large / Mid / Small)</h3><div class="lms-svg-wrap" id="lms-cap-chart"></div><div class="lms-legend" id="lms-cap-legend"></div></section>
          </div>
          <p id="lms-disclaimer">Investment = quantity × buy price. Profit/Loss = current MTM from the portfolio. Industry and market-cap metadata are resolved from holding fields, company_classifications.json, and Yahoo Finance where available; unknown symbols remain Unclassified. Trade-recency is based on the Trade Date currently stored on portfolio rows.</p>
        </div>`;
      renderSvgDonut('lms-company-chart','lms-company-legend',invList,'investment');
      renderSvgDonut('lms-profit-chart','lms-profit-legend',profitList,'profit');
      renderSvgDonut('lms-loss-chart','lms-loss-legend',lossList,'loss');
      renderSvgDonut('lms-industry-chart','lms-industry-legend',indList,'investment');
      renderSvgDonut('lms-cap-chart','lms-cap-legend',capList,'investment');
    }catch(e){document.getElementById('lms-content').innerHTML='<p>'+esc(e.message)+'</p>';}
  }
  // Logbook buttons filter the EXISTING holdings table by eligible CLIENT IDs
  // AND synchronize the Trade Logbook & Client Analytics card below.
  let activePortfolioBucket = null;
  let activeClientIds = null;
  let cachedRecencyClients = null;
  let bucketRequestSerial = 0;

  function portfolioTable(){
    return Array.from(document.querySelectorAll('table')).find(t =>
      t.querySelector('thead input[type="checkbox"]') &&
      t.querySelector('tbody tr')
    ) || null;
  }

  function clientIdForRow(row, clientIndex){
    const fromData = String(row.dataset.client || '').trim();
    if(fromData) return fromData.toLowerCase();
    return String(row.cells[clientIndex]?.textContent || '').trim().toLowerCase();
  }

  function bucketMatches(days, bucket){
    if(days === null || days === undefined || !Number.isFinite(Number(days))) return false;
    const n = Number(days);
    if(bucket === 'recent' || bucket === '0-9') return n >= 0 && n <= 10;
    if(bucket === '10-30' || bucket === '10-29') return n >= 11 && n <= 30;
    if(bucket === '30-60' || bucket === '30-59') return n >= 31 && n <= 60;
    return n > 60;
  }

  function applyPortfolioBucket(){
    const table=portfolioTable();
    if(!table || !activeClientIds) return 0;
    const headers=Array.from(table.querySelectorAll('thead th'));
    let clientIndex=headers.findIndex(th=>/^\s*client\s*$/i.test(th.textContent||''));
    if(clientIndex<0) clientIndex=1;
    let shown=0;
    table.querySelectorAll('tbody tr').forEach(row=>{
      const matches=activeClientIds.has(clientIdForRow(row,clientIndex));
      row.hidden=!matches;
      row.style.display=matches ? '' : 'none';
      if(matches) shown++;
    });
    if(typeof updateTotal==='function') updateTotal();
    const note=document.getElementById('lms-recency-note');
    if(note) note.textContent=activeClientIds.size+' matching clients · '+shown+' holding rows shown';
    return shown;
  }

  function syncLogbookCardUI(eligible, bucket){
    const card=document.getElementById('tradeLogbookCard');
    if(!card) return;
    // Update badge count ("0 clients" -> "N clients")
    const pill=Array.from(card.querySelectorAll('span,div,button')).find(el=>/^\s*\d+\s+clients?\s*$/i.test(el.textContent||''));
    if(pill) pill.textContent=eligible.length+(eligible.length===1?' client':' clients');
    // Populate Matching Clients list if template rendered an empty placeholder
    const emptyBox=Array.from(card.querySelectorAll('div,p,span')).find(el=>/No matching clients found for this filter/i.test(el.textContent||''));
    if(emptyBox && eligible.length>0){
      const listWrap=document.createElement('div');
      listWrap.id='lms-logbook-client-list';
      listWrap.style.cssText='display:flex;flex-direction:column;gap:6px;max-height:260px;overflow:auto;margin-top:8px';
      listWrap.innerHTML=eligible.map(c=>{
        const ageTxt=c.last_trade_date ? (c.days_since_trade+'d ago') : 'Older (>60d)';
        return `<button type="button" data-cid="${esc(c.client_id)}" style="display:flex;justify-content:space-between;align-items:center;padding:8px 10px;border:1px solid #d5e2f2;border-radius:8px;background:#fff;cursor:pointer;text-align:left;font-size:12px;font-weight:700;color:#07377b"><span>${esc(c.client_id)}${c.client_name?' · '+esc(c.client_name):''}</span><span style="font-size:11px;color:#5f748d">${esc(ageTxt)}</span></button>`;
      }).join('');
      let activeDrawerCid = null;
      listWrap.querySelectorAll('button[data-cid]').forEach(btn=>{
        let hoverTimer = null;
        btn.addEventListener('click',(e)=>{
          e.preventDefault();
          if(hoverTimer) clearTimeout(hoverTimer);
          activeDrawerCid = btn.dataset.cid;
          showClient(btn.dataset.cid);
        });
        btn.addEventListener('mouseenter',()=>{
          const cid = btn.dataset.cid;
          if(activeDrawerCid !== cid){
            if(hoverTimer) clearTimeout(hoverTimer);
            hoverTimer = setTimeout(()=>{
              activeDrawerCid = cid;
              showClient(cid);
            }, 120);
          }
        });
        btn.addEventListener('mouseleave',()=>{
          if(hoverTimer) clearTimeout(hoverTimer);
        });
      });
      emptyBox.replaceWith(listWrap);
    }
  }

  function clearPortfolioBucket(){
    bucketRequestSerial++;
    activePortfolioBucket=null;
    activeClientIds=null;
    const table=portfolioTable();
    if(table){
      table.querySelectorAll('tbody tr').forEach(row=>{
        row.hidden=false;
        row.style.display='';
      });
    }
    // Reset any search inputs on the admin page as well if present
    ['searchClient','searchSymbol','searchProduct'].forEach(id=>{
      const inp=document.getElementById(id);
      if(inp && inp.value){
        inp.value='';
        inp.dispatchEvent(new Event('input',{bubbles:true}));
      }
    });
    if(typeof updateTotal==='function') updateTotal();
    const note=document.getElementById('lms-recency-note');
    if(note) note.textContent='Showing all clients and existing holdings';
    const bar=document.getElementById('lms-recency-bar');
    if(bar) bar.querySelectorAll('button[data-bucket]').forEach(b=>b.classList.remove('active'));
    const injectedList=document.getElementById('lms-logbook-client-list');
    if(injectedList) injectedList.remove();
    if(typeof window.setLogbookFilter==='function'){
      document.querySelectorAll('[data-logbook-filter]').forEach(b=>b.classList.remove('active'));
      try{ window.setLogbookFilter('all', null); }catch(_){}
      if(typeof window.refreshTradeLogbook==='function'){
        try{ window.refreshTradeLogbook(); }catch(_){}
      }
    }
  }

  async function showBucket(bucket,label){
    const table=portfolioTable();
    const note=document.getElementById('lms-recency-note');
    if(!table){
      if(note) note.textContent='Portfolio table not found. Refresh the page.';
      return;
    }
    if(activePortfolioBucket===bucket){
      clearPortfolioBucket();
      return;
    }
    const requestId=++bucketRequestSerial;
    activePortfolioBucket=bucket;
    activeClientIds=null;
    if(note) note.textContent='Loading matching clients…';
    const bar=document.getElementById('lms-recency-bar');
    if(bar) bar.querySelectorAll('button[data-bucket]').forEach(b=>b.classList.toggle('active',b.dataset.bucket===bucket));

    const mapToCardFilter={'recent':'0-9','10-30':'10-29','30-60':'30-59','60+':'60+'};
    if(typeof window.setLogbookFilter==='function' && mapToCardFilter[bucket]){
      const targetBtn=document.querySelector('[data-logbook-filter="'+mapToCardFilter[bucket]+'"]');
      try{ window.setLogbookFilter(mapToCardFilter[bucket],targetBtn); }catch(_){}
    }

    try{
      let clientsList = cachedRecencyClients;
      if(!clientsList){
        const controller = new AbortController();
        const timer = setTimeout(()=>controller.abort(), 15000);
        const response=await fetch('/api/admin/trade-recency',{credentials:'same-origin',cache:'no-store',signal:controller.signal});
        clearTimeout(timer);
        const data=await response.json();
        if(!response.ok || !data.success) throw new Error(data.message||'Unable to load trade dates');
        clientsList = data.clients || [];
        cachedRecencyClients = clientsList;
      }
      if(requestId!==bucketRequestSerial) return;
      const eligible=clientsList.filter(c=>bucketMatches(c.days_since_trade,bucket));
      activeClientIds=new Set(eligible.map(c=>String(c.client_id||'').trim().toLowerCase()).filter(Boolean));
      const count=applyPortfolioBucket();
      syncLogbookCardUI(eligible, bucket);
      if(note) note.textContent=eligible.length+' matching clients · '+count+' holding rows · '+label;
    }catch(error){
      if(requestId!==bucketRequestSerial) return;
      activePortfolioBucket=null;
      activeClientIds=null;
      if(bar) bar.querySelectorAll('button[data-bucket]').forEach(b=>b.classList.remove('active'));
      if(note) note.textContent='Could not filter holdings: '+(error.name==='AbortError'?'request timed out':(error.message||'request failed'));
    }
  }

  function installBar(){
    if(document.getElementById('lms-recency-bar'))return true;
    const candidates=Array.from(document.querySelectorAll('h1,h2,h3,h4,div,span,p')).filter(el=>el.children.length<4&&/Portfolio\s*[—-]\s*Click\s*▲\s*\/\s*▼\s*in any header to sort/i.test(el.textContent||''));
    const heading=candidates[0];if(!heading)return false;
    const bar=document.createElement('div');bar.id='lms-recency-bar';bar.innerHTML=`<b style="font-size:12px;color:#0a3475;margin-right:3px">Logbook:</b><button type="button" data-bucket="recent">Traded in last 10 days</button><button type="button" data-bucket="10-30">10–30 days</button><button type="button" data-bucket="30-60">30–60 days</button><button type="button" data-bucket="60+">Above 60 days</button><span id="lms-recency-note">Select a period to view clients</span>`;
    heading.insertAdjacentElement('afterend',bar);
    bar.querySelectorAll('button[data-bucket]').forEach(b=>b.addEventListener('click',()=>{const names={recent:'Traded in last 10 days','10-30':'10–30 days','30-60':'30–60 days','60+':'Above 60 days'};showBucket(b.dataset.bucket,names[b.dataset.bucket]);}));
    const clearButton=document.createElement('button');
    clearButton.type='button';clearButton.id='lms-recency-clear';clearButton.textContent='Clear';
    clearButton.addEventListener('click',function(e){e.preventDefault();e.stopPropagation();clearPortfolioBucket();});
    bar.appendChild(clearButton);
    return true;
  }
  const observer=new MutationObserver(()=>{
    installBar();
    if(activePortfolioBucket && activeClientIds) applyPortfolioBucket();
  });
  observer.observe(document.body,{childList:true,subtree:true});
  installBar();
  document.addEventListener('click',function(ev){
    const button=ev.target.closest('button');
    if(!button) return;
    if(button.id==='lms-recency-clear' || (button.textContent||'').trim().toLowerCase()==='clear'){
      clearPortfolioBucket();
    }
  },true);
  // Clicking a Client ID cell in the desktop portfolio table opens its analytics drawer.
  document.addEventListener('click',function(ev){
    if(ev.target.closest('button,a,input,select,textarea'))return;
    const cell=ev.target.closest('td');if(!cell)return;
    const row=cell.closest('tbody tr');if(!row)return;
    const table=row.closest('table');if(!table||!table.querySelector('thead input[type="checkbox"]'))return;
    const cells=Array.from(row.cells);const firstData=cells.find(td=>!td.querySelector('input[type="checkbox"]'));
    if(cell!==firstData)return;
    const cid=(cell.textContent||'').trim();if(cid)showClient(cid);
  });
})();
</script>
"""
        if "</body>" in admin_html.lower():
            body_close = admin_html.lower().rfind("</body>")
            admin_html = admin_html[:body_close] + selection_limit_script + desktop_analytics_script + admin_html[body_close:]
        else:
            admin_html += selection_limit_script + desktop_analytics_script

        return Response(admin_html, mimetype="text/html")
    except Exception as exc:
        return f"Admin data error: {exc}", 500



# ============================================================
# ADMIN: READ-ONLY DORMAT DETAILS FROM SUPABASE
# Returns the stored Dormat table fields without recalculating or modifying them.
# ============================================================
@app.route("/api/admin/dormat-details", methods=["GET"])
def admin_dormat_details():
    account, auth_error = _require_supervisor()
    if auth_error:
        return auth_error
    db_error = _require_db()
    if db_error:
        return db_error

    try:
        supervisor_id = session.get("supervisor_id")
        records = []
        page_size = 1000
        start = 0
        seen_clients = set()

        # Read every Supabase page so the table is not limited to the first 1,000 rows.
        while True:
            result = (
                supabase.table("dormat")
                .select("*")
                .order("client_id")
                .range(start, start + page_size - 1)
                .execute()
            )
            page = result.data or []
            for row in page:
                client_id = str(row.get("client_id") or row.get("client_code") or "").strip()
                if not client_id:
                    continue
                client_key = client_id.lower()
                if client_key in seen_clients or not _supervisor_can_view(supervisor_id, client_id):
                    continue
                seen_clients.add(client_key)
                # Preserve the exact values and column names stored in Supabase.
                records.append(row)

            if len(page) < page_size:
                break
            start += page_size

        response = jsonify({"success": True, "records": records, "count": len(records)})
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
        return response
    except Exception as exc:
        traceback.print_exc()
        return jsonify({
            "success": False,
            "records": [],
            "message": "Could not load Dormat details from the Supabase dormat table.",
            "error": str(exc),
        }), 500




# ============================================================
# ADMIN: READ-ONLY UPI DETAILS FOR ONE CLIENT
# ============================================================
@app.route("/api/admin/upi-details", methods=["GET"])
def admin_upi_details():
    account, auth_error = _require_supervisor()
    if auth_error:
        return auth_error
    db_error = _require_db()
    if db_error:
        return db_error

    client_id = str(request.args.get("client_id") or "").strip()
    supervisor_id = session.get("supervisor_id")

    try:
        # With an empty main search, show every UPI record the logged-in
        # supervisor is permitted to view. With a Client ID, filter to that ID.
        query = (
            supabase.table("upi")
            .select("id,client_id,upi_id,created_at")
            .order("created_at", desc=True)
        )
        if client_id:
            if not _supervisor_can_view(supervisor_id, client_id):
                return jsonify({"success": True, "records": [], "count": 0})
            query = query.ilike("client_id", client_id)

        records = []
        page_size = 1000
        start = 0
        while True:
            result = query.range(start, start + page_size - 1).execute()
            page = result.data or []
            for row in page:
                row_client_id = str(row.get("client_id") or "").strip()
                if row_client_id and _supervisor_can_view(supervisor_id, row_client_id):
                    records.append(row)
            if len(page) < page_size:
                break
            start += page_size

        response = jsonify({"success": True, "records": records, "count": len(records)})
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
        return response
    except Exception as exc:
        traceback.print_exc()
        return jsonify({
            "success": False,
            "records": [],
            "message": "Could not load UPI details from the Supabase upi table.",
            "error": str(exc),
        }), 500

# ============================================================
# ADMIN: COUNTS FROM THE SUPABASE DORMAT TABLE
# Read-only endpoint; does not change existing client or portfolio logic.
# ============================================================
@app.route("/api/admin/dormat-counts", methods=["GET"])
def admin_dormat_counts():
    account, auth_error = _require_supervisor()
    if auth_error:
        return auth_error
    db_error = _require_db()
    if db_error:
        return db_error

    try:
        supervisor_id = session.get("supervisor_id")
        page_size = 1000
        start = 0
        seen_clients = set()
        counts = {"active": 0, "inactive": 0, "ad": 0, "dormant": 0}

        # Read all pages because Supabase may cap a single response at 1,000 rows.
        while True:
            result = (
                supabase.table("dormat")
                # Read the table's actual columns. Some versions of the dormat
                # table use a suffixed name such as non_trade_days_int.
                .select("*")
                .order("client_id")
                .range(start, start + page_size - 1)
                .execute()
            )
            page = result.data or []
            for row in page:
                client_id = str(row.get("client_id") or row.get("client_code") or "").strip()
                if not client_id:
                    continue
                client_key = client_id.lower()
                if client_key in seen_clients or not _supervisor_can_view(supervisor_id, client_id):
                    continue

                # Resolve the non-trade-days field from the real Supabase row,
                # allowing common schema suffixes (e.g. non_trade_days_int).
                days_value = None
                for column_name, column_value in row.items():
                    normalized_name = re.sub(r"[^a-z0-9]", "", str(column_name).lower())
                    if normalized_name.startswith("nontradedays"):
                        days_value = column_value
                        break
                try:
                    days = int(float(days_value))
                except (TypeError, ValueError):
                    continue
                seen_clients.add(client_key)

                if 0 <= days <= 60:
                    counts["active"] += 1
                elif 61 <= days <= 700:
                    counts["inactive"] += 1
                elif 701 <= days <= 730:
                    counts["ad"] += 1
                elif days > 730:
                    counts["dormant"] += 1

            if len(page) < page_size:
                break
            start += page_size

        response = jsonify({
            "success": True,
            "counts": counts,
            "ranges": {
                "active": "ACTIVE: 0–60 non-trade days",
                "inactive": "INACTIVE: 61–700 non-trade days",
                "ad": "AD: 701–730 non-trade days",
                "dormant": "DORMAT: above 730 non-trade days",
            },
        })
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
        return response
    except Exception as exc:
        traceback.print_exc()
        return jsonify({
            "success": False,
            "message": "Could not load counts from the Supabase dormat table. Check Supabase project availability and the dormat table columns.",
            "error": str(exc),
        }), 500


# ============================================================
# DESKTOP ADMIN: TRADE-RECENCY FILTERS + CLIENT PORTFOLIO ANALYTICS
# Additive endpoints only; existing portfolio and trade processing remain intact.
# ============================================================
@app.route("/api/admin/trade-recency", methods=["GET"])
def admin_trade_recency():
    account, auth_error = _require_supervisor()
    if auth_error:
        return auth_error
    db_error = _require_db()
    if db_error:
        return db_error
    try:
        supervisor_id = session.get("supervisor_id")
        clients = _filter_supervisor_clients(supervisor_id, _load_all_clients())
        # Lightweight direct query on holdings instead of full _load_all_holdings()
        h_res = supabase.table("holdings").select("client_id,trade_date,created_at").execute()
        holdings = _filter_supervisor_holdings(supervisor_id, h_res.data or [])

        latest = {}
        has_holdings = set()
        for h in holdings:
            cid_raw = str(h.get("client_id") or "").strip()
            if not cid_raw:
                continue
            cid_key = cid_raw.lower()
            has_holdings.add(cid_key)
            dt = _clean_trade_date(h.get("trade_date")) or _clean_trade_date(h.get("created_at")) or _clean_trade_date(h.get("created_at"))
            if dt and (cid_key not in latest or dt > latest[cid_key]):
                latest[cid_key] = dt

        today = (datetime.utcnow() + timedelta(hours=5, minutes=30)).date()
        rows = []
        for c in clients:
            cid = str(c.get("client_id") or "").strip()
            cid_key = cid.lower()
            last = latest.get(cid_key)
            if last:
                age = max(0, (today - datetime.strptime(last, "%Y-%m-%d").date()).days)
            elif cid_key in has_holdings:
                # Legacy holdings imported without trade_date belong to older positions (> 60 days)
                age = 999
            else:
                age = None
            rows.append({
                "client_id": cid,
                "client_name": c.get("client_name") or "",
                "last_trade_date": last,
                "days_since_trade": age,
                "has_holdings": cid_key in has_holdings,
            })
        return jsonify({
            "success": True,
            "clients": rows,
            "as_of": today.isoformat(),
            "note": "Last trade date is inferred from holdings trade_date values; legacy holdings without a recorded trade_date are grouped under Above 60 days."
        })
    except Exception as exc:
        traceback.print_exc()
        return jsonify({"success": False, "message": "Could not calculate trade recency.", "error": str(exc)}), 500


def _merge_latest_nonempty_financial_rows(rows):
    """Merge partial daily imports: newest non-empty value wins per field.

    NULL/blank in a newer import is treated as missing data, not as an
    instruction to erase a previously imported financial value. Numeric zero
    remains a valid value and is preserved.
    """
    rows = list(rows or [])
    def sort_key(row):
        row = row or {}
        return (
            str(row.get("record_date") or ""),
            str(row.get("created_at") or ""),
            int(row.get("id") or 0) if str(row.get("id") or "").isdigit() else 0,
        )
    ordered = sorted(rows, key=sort_key)
    merged = {}
    for row in ordered:
        if not isinstance(row, dict):
            continue
        for key, value in row.items():
            if value not in (None, ""):
                merged[key] = value
    latest = ordered[-1] if ordered else {}
    return merged, (latest.get("record_date") if isinstance(latest, dict) else None)


def _extract_client_financials(client_row):
    row = client_row or {}

    def _norm_key(value):
        return re.sub(r"[^a-z0-9]", "", str(value or "").lower())

    normalized_row = {_norm_key(k): v for k, v in row.items()}

    def _pick(*keys, fuzzy=None):
        for k in keys:
            nk = _norm_key(k)
            if nk in normalized_row and normalized_row[nk] not in (None, ""):
                return _clean_number(normalized_row[nk], 0.0)
        if fuzzy:
            for nk, value in normalized_row.items():
                if value not in (None, "") and fuzzy(nk):
                    return _clean_number(value, 0.0)
        return 0.0

    net_debit = _pick("net_debit", "debit", "client_debit")
    net_credit = _pick("net_credit", "credit", "client_credit")
    # Accept common broker/import headings such as MTF Deb, MTF Debit Amt,
    # MTF-Debit, MTF Debit Amount, or abbreviated MTFDEB columns.
    mtf_debit = _pick(
        "mtf_debit", "mtf_deb", "mtf_debit_amount", "mtf_debit_amt", "mtfdeb", "mtfdebamount",
        fuzzy=lambda key: key.startswith("mtf") and ("debit" in key or "deb" in key)
    )
    mtf_cash = _pick("mtf_cash", "mtf_cash_amount", "mtf_cash_amt", fuzzy=lambda key: key.startswith("mtf") and "cash" in key)
    pledge_val = _pick("pledge_value", "pledge", "collateral_value", "pledge_amount", "pledge_amt", fuzzy=lambda key: "pledge" in key or "collateral" in key)

    avail_cash_raw = row.get("available_cash") if "available_cash" in row else row.get("avail_cash")
    if avail_cash_raw not in (None, ""):
        available_cash = _clean_number(avail_cash_raw, 0.0)
    else:
        available_cash = net_credit + mtf_cash - net_debit - mtf_debit

    avail_margin_raw = row.get("available_margin") if "available_margin" in row else row.get("avail_margin")
    if avail_margin_raw not in (None, ""):
        available_margin = _clean_number(avail_margin_raw, 0.0)
    else:
        available_margin = net_credit - net_debit - mtf_debit + mtf_cash + pledge_val

    return {
        "debit": net_debit,
        "net_debit": net_debit,
        "credit": net_credit,
        "net_credit": net_credit,
        "available_cash": available_cash,
        "available_margin": available_margin,
        "mtf_debit": mtf_debit,
        "mtf_cash": mtf_cash,
        "pledge": pledge_val,
        "pledge_value": pledge_val,
    }


@app.route("/api/admin/client-financials-all", methods=["GET"])
def admin_client_financials_all():
    """Return all supervisor-scoped client_financial_details rows for the Admin table."""
    account, auth_error = _require_supervisor()
    if auth_error:
        return auth_error
    db_error = _require_db()
    if db_error:
        return db_error
    try:
        supervisor_id = session.get("supervisor_id")
        rows = [
            row for row in _load_all_client_financial_details()
            if _supervisor_can_view(supervisor_id, row.get("client_id"))
        ]
        return jsonify({
            "success": True,
            "records": rows,
            "client_financial_details": rows,
        })
    except Exception as exc:
        traceback.print_exc()
        return jsonify({
            "success": False,
            "message": "Could not load client financial details.",
            "error": str(exc),
        }), 500


@app.route("/api/admin/aging-all", methods=["GET"])
def admin_aging_all():
    """Return the latest available aging snapshot, restricted to this supervisor's clients.

    Aging is maintained manually in public.aging. Older report dates remain in
    the table; this endpoint displays only the newest as_of_date. Therefore the
    previous snapshot remains visible until a newer dated upload is present.
    """
    account, auth_error = _require_supervisor()
    if auth_error:
        return auth_error
    db_error = _require_db()
    if db_error:
        return db_error

    try:
        supervisor_id = session.get("supervisor_id")
        page_size = 1000
        start = 0
        latest_date = None
        latest_rows = []
        columns = (
            "client_id,current_dr_cr,t_3,t_4,t_5_br_sqr_off,"
            "t_6_ho_sqr_off,t_7_ho_sqr_off,t_8_ho_sqr_off,as_of_date"
        )

        # Read newest dates first. Stop as soon as records from an older date
        # are reached, so only the latest complete snapshot is sent to Admin.
        while True:
            result = (
                supabase.table("aging")
                .select(columns)
                .order("as_of_date", desc=True)
                .order("client_id")
                .range(start, start + page_size - 1)
                .execute()
            )
            page = result.data or []
            if not page:
                break

            for row in page:
                row_date = str(row.get("as_of_date") or "").strip()
                if latest_date is None:
                    latest_date = row_date
                if row_date != latest_date:
                    # The query is ordered newest-first; older snapshots are
                    # retained in Supabase but are not part of this response.
                    break
                if _supervisor_can_view(supervisor_id, row.get("client_id")):
                    latest_rows.append(row)
            else:
                if len(page) < page_size:
                    break
                start += page_size
                continue
            break

        response = jsonify({
            "success": True,
            "records": latest_rows,
            "aging": latest_rows,
            "as_of_date": latest_date,
            "count": len(latest_rows),
        })
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
        return response
    except Exception as exc:
        traceback.print_exc()
        return jsonify({
            "success": False,
            "message": "Could not load aging details.",
            "error": str(exc),
        }), 500


@app.route("/api/admin/aging-90days-all", methods=["GET"])
def admin_aging_90days_all():
    """Return the newest available 90-day aging snapshot for this supervisor.

    Data is manually imported into public.aging_90days. Older snapshots remain
    stored; Admin displays only rows from the newest as_of_date. Thus the last
    uploaded snapshot remains visible until a newer daily import is completed.
    """
    account, auth_error = _require_supervisor()
    if auth_error:
        return auth_error
    db_error = _require_db()
    if db_error:
        return db_error

    try:
        supervisor_id = session.get("supervisor_id")
        page_size = 1000
        start = 0
        latest_date = None
        latest_rows = []
        columns = (
            "client_code,currbalance,t_70,t_75,t_80,t_85,t_86,t_87,"
            "t_88,t_89,t_90,total_stock_value,collateral_value,as_of_date"
        )

        while True:
            result = (
                supabase.table("aging_90days")
                .select(columns)
                .order("as_of_date", desc=True)
                .order("client_code")
                .range(start, start + page_size - 1)
                .execute()
            )
            page = result.data or []
            if not page:
                break

            for row in page:
                row_date = str(row.get("as_of_date") or "").strip()
                if latest_date is None:
                    latest_date = row_date
                if row_date != latest_date:
                    break
                if _supervisor_can_view(supervisor_id, row.get("client_code")):
                    latest_rows.append(row)
            else:
                if len(page) < page_size:
                    break
                start += page_size
                continue
            break

        response = jsonify({
            "success": True,
            "records": latest_rows,
            "aging_90days": latest_rows,
            "as_of_date": latest_date,
            "count": len(latest_rows),
        })
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
        return response
    except Exception as exc:
        traceback.print_exc()
        return jsonify({
            "success": False,
            "message": "Could not load 90 days aging details.",
            "error": str(exc),
        }), 500


@app.route("/api/admin/client-financials/<client_id>", methods=["GET"])
def admin_client_financials_fast(client_id):
    """Return only the latest financial snapshot for quick hover/click refresh."""
    account, auth_error = _require_supervisor()
    if auth_error:
        return auth_error
    db_error = _require_db()
    if db_error:
        return db_error
    cid = str(client_id or "").strip()
    if not cid or not _supervisor_can_view(session.get("supervisor_id"), cid):
        return jsonify({"success": False, "message": "Client is outside your access scope."}), 403
    try:
        financial_row = {}
        record_date = None
        source = None
        try:
            result = supabase.table("client_financial_details").select("*").ilike("client_id", f"%{cid}%").limit(500).execute()
            rows = [
                r for r in (result.data or [])
                if str(r.get("client_id") or "").strip().lower() == cid.lower()
            ]
            if rows:
                financial_row, record_date = _merge_latest_nonempty_financial_rows(rows)
                source = "client_financial_details"
        except Exception as exc:
            print(f"[CLIENT FINANCIALS FAST] Details table read failed for {cid}: {exc}")
        fallback = {}
        try:
            result = supabase.table("clients").select("*").ilike("client_id", cid).limit(1).execute()
            if result.data:
                fallback = result.data[0] or {}
        except Exception as exc:
            print(f"[CLIENT FINANCIALS FAST] Clients fallback read failed for {cid}: {exc}")
        merged = dict(fallback)
        merged.update({k:v for k,v in financial_row.items() if v not in (None, "")})
        financials = _extract_client_financials(merged)
        financials["source"] = source or ("clients" if fallback else "default")
        financials["record_date"] = record_date
        return jsonify({"success": True, "client_id": cid, "financials": financials, "financial_details": financials})
    except Exception as exc:
        traceback.print_exc()
        return jsonify({"success": False, "message": "Could not load client financial details.", "error": str(exc)}), 500


@app.route("/api/admin/client-analytics/<client_id>", methods=["GET"])
def admin_client_analytics(client_id):
    """Supervisor-scoped portfolio analytics; keeps existing endpoint URL."""
    account, auth_error = _require_supervisor()
    if auth_error:
        return auth_error
    db_error = _require_db()
    if db_error:
        return db_error
    cid = str(client_id or "").strip()
    if not cid or not _supervisor_can_view(session.get("supervisor_id"), cid):
        return jsonify({"success": False, "message": "Client is outside your access scope."}), 403
    try:
        result = supabase.table("holdings").select("*").ilike("client_id", cid).execute()
        company, industry, market_cap = {}, {}, {}
        total_invested = total_pnl = current_value = 0.0
        trade_dates = set()
        latest_date = None
        today = (datetime.utcnow() + timedelta(hours=5, minutes=30)).date()
        week_start = today - timedelta(days=today.weekday())
        month_start = today.replace(day=1)
        quarter_month = ((today.month - 1) // 3) * 3 + 1
        quarter_start = today.replace(month=quarter_month, day=1)
        fy_year = today.year if today.month >= 4 else today.year - 1
        fy_start = today.replace(year=fy_year, month=4, day=1)
        week_days, month_days, quarter_days, fy_days = set(), set(), set(), set()

        rows = result.data or []
        unresolved_syms = []
        for h in rows:
            sym_u = str(h.get("symbol") or "").strip().upper()
            db_ind = str(h.get("industry") or "").strip()
            db_cap = str(h.get("market_cap") or "").strip()
            if (not db_ind or db_ind == "Unclassified") or (not db_cap or db_cap == "Unclassified"):
                unresolved_syms.append(sym_u)
        if unresolved_syms:
            _resolve_symbols_metadata_parallel(unresolved_syms)

        for h in rows:
            symbol = str(h.get("symbol") or "-").strip().upper()
            qty = _clean_number(h.get("quantity"))
            buy = _clean_number(h.get("buy_price"))
            ltp = _clean_number(h.get("ltp"), buy)
            invested = qty * buy
            value = qty * ltp
            pnl = (ltp - buy) * qty
            total_invested += invested
            current_value += value
            total_pnl += pnl
            item = company.setdefault(symbol, {"name": symbol, "invested": 0.0, "pnl": 0.0})
            item["invested"] += invested
            item["pnl"] += pnl

            db_ind = str(h.get("industry") or h.get("sector") or h.get("industry_name") or "").strip()
            db_cap = str(h.get("market_cap") or "").strip()
            norm_symbol = _normalize_symbol_key(symbol)
            meta = COMPANY_CLASSIFICATIONS.get(symbol) or COMPANY_CLASSIFICATIONS.get(norm_symbol) or {}
            need_remote = (not db_ind or db_ind == "Unclassified") and not meta.get("industry") or (not db_cap or db_cap == "Unclassified") and not meta.get("market_cap")
            yf_meta = _yahoo_symbol_metadata(norm_symbol) if need_remote else {}

            sector = (db_ind if db_ind and db_ind != "Unclassified" else "") or meta.get("industry") or yf_meta.get("industry") or "Unclassified"
            industry[sector] = industry.get(sector, 0.0) + invested

            raw_cap = ((db_cap if db_cap and db_cap != "Unclassified" else "") or meta.get("market_cap") or yf_meta.get("market_cap") or "Unclassified").strip().title()
            if raw_cap in ("Large", "Largecap", "Large-Cap"):
                raw_cap = "Large Cap"
            elif raw_cap in ("Mid", "Midcap", "Mid-Cap"):
                raw_cap = "Mid Cap"
            elif raw_cap in ("Small", "Smallcap", "Small-Cap"):
                raw_cap = "Small Cap"
            cap = raw_cap if raw_cap in ("Large Cap", "Mid Cap", "Small Cap") else "Unclassified"
            market_cap[cap] = market_cap.get(cap, 0.0) + invested

            dt = _clean_trade_date(h.get("trade_date"))
            if dt:
                trade_dates.add(dt)
                try:
                    day = datetime.strptime(dt, "%Y-%m-%d").date()
                    if latest_date is None or day > latest_date:
                        latest_date = day
                    if day >= week_start: week_days.add(dt)
                    if day >= month_start: month_days.add(dt)
                    if day >= quarter_start: quarter_days.add(dt)
                    if day >= fy_start: fy_days.add(dt)
                except Exception:
                    pass

        # Financial balances are imported into client_financial_details.
        # The previous implementation only checked the clients table, so the
        # populated daily financial rows shown in Supabase were never used.
        financial_row = {}
        financial_source = None
        financial_record_date = None

        try:
            fin_res = (
                supabase.table("client_financial_details")
                .select("*")
                .ilike("client_id", cid)
                .limit(500)
                .execute()
            )
            financial_rows = list(fin_res.data or [])

            # Merge partial imports field-by-field. A newer row's NULL/blank
            # should not hide an older valid MTF/pledge value; zero is valid.
            if financial_rows:
                financial_row, financial_record_date = _merge_latest_nonempty_financial_rows(financial_rows)
                financial_source = "client_financial_details"
        except Exception as fin_exc:
            # Keep the existing clients-table fallback for installations where
            # the financial-details table has not been created or is unavailable.
            print(f"[CLIENT FINANCIALS] Could not read client_financial_details for {cid}: {fin_exc}")

        # Older deployments may still store some financial fields on clients.
        # Use those as fallback values, while preserving valid values (including
        # numeric zero) from the latest financial-details record.
        fallback_row = {}
        try:
            c_res = (
                supabase.table("clients")
                .select("*")
                .ilike("client_id", cid)
                .limit(1)
                .execute()
            )
            if c_res.data:
                fallback_row = c_res.data[0] or {}
        except Exception as client_exc:
            print(f"[CLIENT FINANCIALS] Could not read clients fallback for {cid}: {client_exc}")

        merged_financial_row = dict(fallback_row)
        merged_financial_row.update({
            key: value for key, value in financial_row.items()
            if value not in (None, "")
        })
        client_financials = _extract_client_financials(merged_financial_row)
        client_financials["source"] = financial_source or ("clients" if fallback_row else "default")
        client_financials["record_date"] = financial_record_date

        return jsonify({
            "success": True, "client_id": cid,
            "holdings_count": len(result.data or []),
            "total_invested": total_invested, "current_value": current_value,
            "total_pnl": total_pnl,
            "financials": client_financials,
            "financial_details": client_financials,
            "companies": sorted(company.values(), key=lambda x: x["invested"], reverse=True),
            "industries": [{"name": k, "invested": v} for k, v in sorted(industry.items(), key=lambda x: x[1], reverse=True)],
            "market_caps": [{"name": k, "invested": v} for k, v in sorted(market_cap.items(), key=lambda x: x[1], reverse=True)],
            "last_trade_date": latest_date.isoformat() if latest_date else None,
            "trading_days": {"week": len(week_days), "month": len(month_days), "quarter": len(quarter_days), "financial_year": len(fy_days)},
            "industry_note": "Industry uses holding industry/sector, local company_classifications.json, then Yahoo Finance assetProfile metadata; symbols unavailable from sources remain Unclassified.",
            "market_cap_note": "Market cap uses local AMFI classifications first, then Yahoo Finance market-cap data with approximate ₹5,000 crore/₹20,000 crore thresholds; unavailable symbols remain Unclassified."
        })
    except Exception as exc:
        traceback.print_exc()
        return jsonify({"success": False, "message": "Could not load client analytics.", "error": str(exc)}), 500


# ============================================================
# MOBILE ADMIN MTM MONITOR
# ============================================================
# This is an additional mobile presentation layer. It reuses the
# existing authentication, Supabase data, LTP values and MTM
# calculation. The desktop /admin page is not modified.
# ============================================================

MOBILE_REFRESH_MS = 5000


@app.route("/mobile-admin")
def mobile_admin():
    """Dedicated portrait-first Admin MTM monitor."""
    if supabase is None:
        return render_template("index.html", error=supabase_config_error)

    supervisor_id = session.get("supervisor_id")
    account = _get_supervisor(supervisor_id)
    if not account:
        return redirect(url_for("login"))

    # The mobile UI is deliberately self-contained so no existing
    # desktop template/CSS/JS needs to be changed.
    return Response(r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="theme-color" content="#063b82">
<title>LM Securities — Mobile MTM</title>
<style>
:root{
  --blue:#063b82;
  --blue2:#0754a8;
  --blue3:#0b6dcc;
  --deep:#032d68;
  --green:#12d96b;
  --red:#ff4d5e;
  --white:#fff;
  --ink:#092c5f;
  --muted:#6d83a3;
  --line:#dfe8f4;
  --surface:#f5f8fc;
}
*{box-sizing:border-box}
html,body{margin:0;min-height:100%;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Arial,sans-serif;background:var(--surface);color:var(--ink)}
body{padding-bottom:calc(72px + env(safe-area-inset-bottom))}
button{font:inherit}
.app{min-height:100vh;background:linear-gradient(180deg,var(--blue) 0 190px,var(--surface) 190px)}
.header{position:sticky;top:0;z-index:30;color:#fff;background:linear-gradient(135deg,#063b82,#0754a8);padding:calc(10px + env(safe-area-inset-top)) 16px 14px;box-shadow:0 2px 12px rgba(0,35,80,.25)}
.headrow{display:flex;align-items:center;gap:12px}
.iconbtn{width:42px;height:42px;border:0;background:rgba(255,255,255,.10);border-radius:12px;color:#fff;font-size:24px;display:grid;place-items:center;cursor:pointer}
.brand{font-weight:800;font-size:19px;letter-spacing:.1px;flex:1}
.sub{font-size:10px;opacity:.75;letter-spacing:.7px;margin-top:1px}
.market{display:flex;align-items:center;gap:6px;font-size:11px;font-weight:700;white-space:nowrap}
.dot{width:8px;height:8px;border-radius:50%;background:var(--green);box-shadow:0 0 0 3px rgba(18,217,107,.12)}
.summary{margin:12px 0 0;padding:12px 14px;border-radius:15px;background:linear-gradient(135deg,#0b6dcc,#0754a8);box-shadow:inset 0 1px 0 rgba(255,255,255,.12)}
.summaryline{display:flex;align-items:center;justify-content:space-between;gap:10px}
.summarylabel{font-size:12px;font-weight:700;opacity:.92}
.total{font-size:23px;font-weight:850;color:var(--green);margin-top:3px}
.updated{font-size:10px;opacity:.78;text-align:right}
.content{max-width:760px;margin:0 auto;padding:10px 10px 14px}
.toolbar{display:flex;align-items:center;justify-content:space-between;padding:4px 4px 8px}
.title{font-size:13px;font-weight:800;color:var(--ink)}
.count{font-size:11px;color:var(--muted)}
.list{background:#fff;border-radius:14px;overflow:hidden;box-shadow:0 2px 12px rgba(25,65,110,.08)}
.row{width:100%;border:0;border-bottom:1px solid var(--line);background:#fff;display:grid;grid-template-columns:minmax(0,1fr) auto 20px;gap:8px;align-items:center;text-align:left;padding:9px 9px 9px 12px;min-height:55px;cursor:pointer}
.row:last-child{border-bottom:0}
.row:active{background:#edf5ff}
.primary{min-width:0}
.client{font-size:13px;font-weight:850;color:var(--ink);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.symbol{font-size:10px;color:var(--muted);font-weight:650;margin-top:2px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.qty{font-size:10px;color:#466487;text-align:right;white-space:nowrap}
.mtm{font-size:13px;font-weight:850;white-space:nowrap;text-align:right}
.profit{color:#08ad55}.loss{color:var(--red)}.zero{color:#5d718d}
.arrow{font-size:19px;color:#6b8caf;text-align:center}
.empty{padding:32px 18px;text-align:center;color:var(--muted);font-size:13px}
.drawer{position:fixed;inset:0;z-index:100;pointer-events:none}
.scrim{position:absolute;inset:0;background:rgba(0,18,45,.48);opacity:0;transition:.2s}
.panel{position:absolute;left:0;top:0;bottom:0;width:min(82vw,330px);background:linear-gradient(180deg,#063b82,#032d68);color:#fff;transform:translateX(-102%);transition:.22s;box-shadow:8px 0 30px rgba(0,0,0,.22);padding:calc(16px + env(safe-area-inset-top)) 14px 18px}
.drawer.open{pointer-events:auto}.drawer.open .scrim{opacity:1}.drawer.open .panel{transform:translateX(0)}
.drawerbrand{display:flex;align-items:center;gap:10px;padding:8px 8px 18px}
.logo{width:42px;height:42px;border-radius:50%;background:#fff;color:#0754a8;display:grid;place-items:center;font-size:19px;font-weight:900}
.drawerbrand strong{font-size:17px}.drawerbrand small{display:block;font-size:9px;opacity:.75;letter-spacing:.7px}
.menu{display:flex;flex-direction:column;gap:4px}
.menu button{border:0;background:transparent;color:#fff;text-align:left;border-radius:11px;padding:13px 12px;font-weight:700;display:flex;gap:12px;align-items:center;cursor:pointer}
.menu button.active,.menu button:active{background:rgba(255,255,255,.13)}
.menu .ico{width:22px;text-align:center;font-size:18px}
.drawerfoot{position:absolute;left:20px;bottom:calc(20px + env(safe-area-inset-bottom));font-size:10px;opacity:.8}
.detail{position:fixed;inset:0;z-index:80;background:var(--surface);overflow:auto;transform:translateX(100%);transition:.22s}
.detail.open{transform:translateX(0)}
.detailhead{position:sticky;top:0;z-index:2;background:linear-gradient(135deg,#063b82,#0754a8);color:#fff;padding:calc(10px + env(safe-area-inset-top)) 14px 14px;display:flex;align-items:center;gap:10px}
.detailhead h2{font-size:18px;margin:0;flex:1}.more{font-size:22px}
.detailbody{padding:12px 10px 30px;max-width:760px;margin:auto}
.clientcard,.mtmcard,.holdcard{background:#fff;border-radius:15px;box-shadow:0 2px 12px rgba(25,65,110,.08);margin-bottom:10px}
.clientcard{background:linear-gradient(135deg,#0b6dcc,#0754a8);color:#fff;padding:15px;display:flex;align-items:center;gap:12px}
.avatar{width:50px;height:50px;border-radius:50%;background:#2c82ed;display:grid;place-items:center;font-weight:900}
.cid{font-size:17px;font-weight:850}.caption{font-size:10px;opacity:.75;margin-top:2px}
.badge{margin-left:auto;background:var(--green);color:#063b2a;border-radius:20px;padding:6px 9px;font-size:10px;font-weight:900}
.mtmcard{padding:14px}.mtmcard label{font-size:11px;color:var(--muted);font-weight:700}.bigmtm{font-size:25px;font-weight:900;margin-top:3px}
.holdcard{padding:12px}.holdtitle{font-size:14px;font-weight:850;margin:2px 2px 10px}
table{width:100%;border-collapse:collapse;font-size:11px}th{text-align:left;color:#59728f;font-weight:700;padding:8px 4px;border-bottom:1px solid var(--line)}td{padding:9px 4px;border-bottom:1px solid var(--line);font-weight:650}td.num,th.num{text-align:right}.totals{margin-top:10px;background:#dceeff;border-radius:12px;padding:11px;display:flex;justify-content:space-between;gap:10px}.totals small{display:block;color:#35638e;font-size:10px}.totals strong{display:block;margin-top:4px;font-size:15px}.loading{padding:20px;text-align:center;color:var(--muted)}
.bottom{position:fixed;z-index:40;left:0;right:0;bottom:0;background:#fff;border-top:1px solid var(--line);display:grid;grid-template-columns:repeat(4,1fr);padding:6px 5px calc(6px + env(safe-area-inset-bottom));box-shadow:0 -3px 15px rgba(0,40,90,.08)}
.bottom button{border:0;background:transparent;color:#7890ad;font-size:10px;font-weight:700;padding:4px;display:flex;flex-direction:column;align-items:center;gap:3px}
.bottom button.active{color:#0764d1}.bottom i{font-style:normal;font-size:18px}
@media(min-width:700px){.header{padding-left:max(16px,calc((100vw - 760px)/2 + 16px));padding-right:max(16px,calc((100vw - 760px)/2 + 16px))}.content{padding-top:14px}.row{min-height:58px}}
</style>
</head>
<body>
<div class="app">
  <header class="header">
    <div class="headrow">
      <button class="iconbtn" aria-label="Open menu" onclick="openDrawer()">☰</button>
      <div class="brand">LM Securities<div class="sub">YOUR WEALTH YOUR PRIORITY</div></div>
      <div class="market"><span class="dot"></span><span>LIVE<br>MTM</span></div>
    </div>
    <div class="summary">
      <div class="summaryline">
        <div><div class="summarylabel">Live Portfolio (MTM)</div><div id="total" class="total">+ ₹0</div></div>
        <div class="updated">Market <b>● Open</b><br><span id="updated">Updating…</span></div>
      </div>
    </div>
  </header>

  <main class="content">
    <div class="toolbar"><div class="title">Top Movers (by MTM)</div><div id="count" class="count">0 entries</div></div>
    <div id="list" class="list"><div class="loading">Loading live MTM…</div></div>
  </main>
</div>

<div id="drawer" class="drawer" aria-hidden="true">
  <div class="scrim" onclick="closeDrawer()"></div>
  <aside class="panel">
    <div class="drawerbrand"><div class="logo">LM</div><div><strong>LM Securities</strong><small>YOUR WEALTH YOUR PRIORITY</small></div></div>
    <nav class="menu">
      <button class="active" onclick="closeDrawer()"><span class="ico">▥</span> Client Portfolio</button>
      <button onclick="go('/admin')"><span class="ico">👥</span> All Clients (MTM)</button>
      <button onclick="go('/admin')"><span class="ico">★</span> Watchlist</button>
      <button onclick="go('/admin')"><span class="ico">▣</span> Reports</button>
      <button onclick="go('/admin')"><span class="ico">⚙</span> Settings</button>
      <button onclick="go('/change-password')"><span class="ico">🔒</span> Password</button>
      <button onclick="go('/logout')"><span class="ico">↪</span> Logout</button>
    </nav>
    <div class="drawerfoot"><span class="dot" style="display:inline-block"></span> Live Data &nbsp;·&nbsp; Powered by Supabase</div>
  </aside>
</div>

<div id="detail" class="detail" aria-hidden="true">
  <div class="detailhead">
    <button class="iconbtn" onclick="closeDetail()" aria-label="Back">‹</button>
    <h2>Client Details</h2><div class="more">⋮</div>
  </div>
  <div id="detailbody" class="detailbody"><div class="loading">Loading portfolio…</div></div>
</div>

<nav class="bottom">
  <button class="active" onclick="window.scrollTo({top:0,behavior:'smooth'})"><i>⌂</i>Portfolio</button>
  <button onclick="go('/admin')"><i>▥</i>Watchlist</button>
  <button onclick="go('/admin')"><i>♧</i>Alerts</button>
  <button onclick="openDrawer()"><i>▦</i>More</button>
</nav>

<script>
const REFRESH_MS = %d;
let timer = null;

function money(v){
  const n = Number(v || 0);
  const sign = n > 0 ? '+ ' : n < 0 ? '- ' : '';
  return sign + '₹' + Math.abs(n).toLocaleString('en-IN',{maximumFractionDigits:2});
}
function cls(v){ return Number(v)>0 ? 'profit' : Number(v)<0 ? 'loss' : 'zero'; }
function esc(s){
  return String(s ?? '').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
}
function openDrawer(){document.getElementById('drawer').classList.add('open');}
function closeDrawer(){document.getElementById('drawer').classList.remove('open');}
function go(url){window.location.href=url;}
function openDetail(cid){loadDetail(cid);}
function closeDetail(){document.getElementById('detail').classList.remove('open');}

async function loadMTM(){
  try{
    const r = await fetch('/api/mobile/mtm',{cache:'no-store',credentials:'same-origin'});
    if(r.status===401){window.location.href='/';return;}
    const d = await r.json();
    if(!r.ok || !d.success) throw new Error(d.message || 'Could not load MTM');
    const rows = Array.isArray(d.rows) ? d.rows : [];
    rows.sort((a,b)=>Number(b.mtm||0)-Number(a.mtm||0));
    document.getElementById('total').textContent = money(d.total_mtm);
    document.getElementById('count').textContent = rows.length + (rows.length===1?' entry':' entries');
    document.getElementById('updated').textContent = new Date(d.updated_at || Date.now()).toLocaleTimeString([], {hour:'2-digit',minute:'2-digit',second:'2-digit'});
    const list = document.getElementById('list');
    if(!rows.length){list.innerHTML='<div class="empty">No active portfolio entries found.</div>';return;}
    list.innerHTML = rows.map(x => `
      <button class="row" onclick="openDetail('${esc(x.client_id)}')">
        <div class="primary"><div class="client">${esc(x.client_id)}</div><div class="symbol">${esc(x.symbol || '-')}</div></div>
        <div><div class="qty">Qty: ${Number(x.qty||0).toLocaleString('en-IN',{maximumFractionDigits:2})}</div><div class="mtm ${cls(x.mtm)}">${money(x.mtm)}</div></div>
        <div class="arrow">›</div>
      </button>`).join('');
  }catch(e){
    document.getElementById('list').innerHTML = '<div class="empty">Unable to refresh live MTM. Please retry.</div>';
    console.error(e);
  }
}

async function loadDetail(cid){
  const panel=document.getElementById('detail');
  const body=document.getElementById('detailbody');
  panel.classList.add('open'); body.innerHTML='<div class="loading">Loading portfolio…</div>';
  try{
    const r=await fetch('/api/mobile/client/'+encodeURIComponent(cid),{cache:'no-store',credentials:'same-origin'});
    const d=await r.json();
    if(!r.ok || !d.success) throw new Error(d.message||'Could not load client');
    const rows=d.holdings||[];
    const bodyRows=rows.map(h=>`<tr>
      <td><b>${esc(h.symbol)}</b><br><small>${esc(h.product)}</small></td>
      <td class="num">${Number(h.qty||0).toLocaleString('en-IN',{maximumFractionDigits:2})}</td>
      <td class="num">${Number(h.buy_price||0).toLocaleString('en-IN',{minimumFractionDigits:2,maximumFractionDigits:2})}</td>
      <td class="num ${cls(h.mtm)}">${money(h.mtm)}</td>
    </tr>`).join('');
    body.innerHTML=`
      <section class="clientcard"><div class="avatar">LM</div><div><div class="cid">${esc(d.client_id)}</div><div class="caption">Client ID</div></div><div class="badge">${esc(d.status||'NORMAL')}</div></section>
      <section class="mtmcard"><label>Total MTM</label><div class="bigmtm ${cls(d.total_mtm)}">${money(d.total_mtm)}</div></section>
      <section class="holdcard"><div class="holdtitle">Holdings</div>
        <table><thead><tr><th>Symbol</th><th class="num">Qty</th><th class="num">Buy Price</th><th class="num">MTM</th></tr></thead>
        <tbody>${bodyRows || '<tr><td colspan="4" style="text-align:center">No holdings</td></tr>'}</tbody></table>
        <div class="totals"><div><small>Total Holdings Value</small><strong>₹ ${Number(d.total_value||0).toLocaleString('en-IN',{maximumFractionDigits:2})}</strong></div><div style="text-align:right"><small>Total MTM</small><strong class="${cls(d.total_mtm)}">${money(d.total_mtm)}</strong></div></div>
      </section>`;
  }catch(e){body.innerHTML='<div class="empty">Unable to load client details.</div>';console.error(e);}
}

loadMTM();
timer=setInterval(loadMTM, REFRESH_MS);
document.addEventListener('visibilitychange',()=>{ if(document.hidden){clearInterval(timer);} else {loadMTM();timer=setInterval(loadMTM,REFRESH_MS);} });
</script>
</body>
</html>""" % MOBILE_REFRESH_MS, mimetype="text/html")


@app.route("/api/mobile/mtm", methods=["GET"])
def mobile_mtm():
    """Return the same existing holdings/LTP/MTM data for the mobile monitor."""
    account, auth_error = _require_supervisor()
    if auth_error:
        return auth_error
    db_error = _require_db()
    if db_error:
        return db_error

    try:
        holdings = _filter_supervisor_holdings(
            session.get("supervisor_id"),
            _load_all_holdings()
        )
        rows = []
        for h in holdings:
            rows.append({
                "id": h.get("id"),
                "portfolio_id": h.get("portfolio_id"),
                "client_id": h.get("client_id"),
                "symbol": h.get("symbol"),
                "product": h.get("product"),
                "exchange": h.get("exchange"),
                "qty": _clean_number(h.get("qty")),
                "buy_price": _clean_number(h.get("buy_price")),
                "ltp": _clean_number(h.get("ltp"), h.get("buy_price")),
                "mtm": _clean_number(h.get("mtm")),
            })

        rows.sort(key=lambda x: x["mtm"], reverse=True)
        total_mtm = sum(x["mtm"] for x in rows)

        response = jsonify({
            "success": True,
            "rows": rows,
            "total_mtm": total_mtm,
            "updated_at": datetime.now().isoformat(),
        })
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
        return response
    except Exception as exc:
        traceback.print_exc()
        return jsonify({
            "success": False,
            "message": "Could not load mobile MTM.",
            "error": str(exc),
        }), 500


@app.route("/api/mobile/client/<client_id>", methods=["GET"])
def mobile_client_details(client_id):
    """Return complete portfolio details for one authorized client."""
    account, auth_error = _require_supervisor()
    if auth_error:
        return auth_error
    db_error = _require_db()
    if db_error:
        return db_error

    client_id = str(client_id or "").strip()
    if not client_id or not _supervisor_can_view(session.get("supervisor_id"), client_id):
        return jsonify({"success": False, "message": "Client is outside your access scope."}), 403

    try:
        result = (
            supabase.table("holdings")
            .select("*")
            .ilike("client_id", client_id)
            .execute()
        )
        rows = []
        for h in result.data or []:
            qty = _clean_number(h.get("quantity"))
            buy = _clean_number(h.get("buy_price"))
            ltp = _clean_number(h.get("ltp"), buy)
            mtm = (ltp - buy) * qty
            rows.append({
                "id": h.get("id"),
                "portfolio_id": h.get("portfolio_id"),
                "symbol": h.get("symbol") or "-",
                "product": _product_for_holding(h),
                "exchange": h.get("exchange") or "-",
                "trade_date": h.get("trade_date"),
                "qty": qty,
                "buy_price": buy,
                "ltp": ltp,
                "sell_qty": _clean_number(h.get("sell_quantity") or h.get("sell_qty")),
                "sell_price": _clean_number(h.get("sell_price")),
                "net_qty": qty,
                "net_buy_price": buy,
                "market_value": qty * ltp,
                "mtm": mtm,
            })
        rows.sort(key=lambda x: x["mtm"], reverse=True)

        total_mtm = sum(x["mtm"] for x in rows)
        total_value = sum(x["market_value"] for x in rows)

        return jsonify({
            "success": True,
            "client_id": client_id,
            "status": "NORMAL" if not any(str(x["product"]).upper() == "MTF" for x in rows) else "MTF",
            "holdings": rows,
            "total_mtm": total_mtm,
            "total_value": total_value,
            "updated_at": datetime.now().isoformat(),
        })
    except Exception as exc:
        traceback.print_exc()
        return jsonify({
            "success": False,
            "message": "Could not load client details.",
            "error": str(exc),
        }), 500


@app.route("/api/ltp/latest", methods=["GET"])
def latest_ltp():
    """Return the latest LTP/MTM values already stored in Supabase.

    IMPORTANT: this endpoint NEVER calls BSE/NSE and NEVER writes to Supabase.
    The background LTP worker is the only component that fetches market prices
    and updates the holdings table. This endpoint only reads the same holdings
    data used by the Admin page and returns it to the browser.
    """
    if supabase is None:
        return jsonify({"success": False, "message": supabase_config_error}), 500

    supervisor_id = session.get("supervisor_id")
    account = _get_supervisor(supervisor_id)
    if not account:
        return jsonify({"success": False, "message": "Login required."}), 401

    try:
        # Use the existing central holdings loader so supervisor filtering,
        # pagination, Product mapping, LTP and MTM calculation stay identical
        # to the normal /admin page.
        holdings = _filter_supervisor_holdings(
            supervisor_id,
            _load_all_holdings()
        )

        live_rows = []
        for h in holdings:
            live_rows.append({
                "id": h.get("id"),
                "portfolio_id": h.get("portfolio_id"),
                "client_id": h.get("client_id"),
                "qty": _clean_number(h.get("qty")),
                "buy_price": _clean_number(h.get("buy_price")),
                "ltp": _clean_number(h.get("ltp"), h.get("buy_price")),
                "mtm": _clean_number(h.get("mtm")),
                "hide": h.get("hide"),
            })

        response = jsonify({
            "success": True,
            "holdings": live_rows,
            "updated_at": datetime.now().isoformat(),
        })
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
        return response

    except Exception as exc:
        print(f"[LTP API] Latest-value refresh failed: {exc}")
        traceback.print_exc()
        return jsonify({
            "success": False,
            "message": "Could not read latest LTP values.",
            "error": str(exc),
        }), 500

# ============================================================
# BSE / NSE LIVE LTP UPDATER
# ============================================================

BSE_API_URL = "https://api.bseindia.com/BseIndiaAPI/api/getScripHeaderData/w"
NSE_HOME_URL = "https://www.nseindia.com/"
NSE_QUOTE_URL = "https://www.nseindia.com/api/quote-equity"

BSE_MASTER_FILE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "BSEsecurity list.xlsx"
)

# Target refresh interval between cycles.
BSE_LTP_UPDATE_INTERVAL = 2

# Number of simultaneous market-data requests.
# 8 is deliberately kept moderate to avoid excessive exchange requests.
LTP_FETCH_WORKERS = 48

# Number of simultaneous database updates.
LTP_DB_WORKERS = 6

_BSE_CODE_MAP = None
_BSE_CODE_MAP_LOCK = threading.Lock()

# One HTTP session per worker thread.
_LTP_THREAD_LOCAL = threading.local()


def _get_ltp_session():
    """Return a reusable requests session for the current worker thread."""
    session = getattr(_LTP_THREAD_LOCAL, "session", None)

    if session is None:
        session = requests.Session()

        session.headers.update({
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/131.0.0.0 Safari/537.36"
            ),
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "en-US,en;q=0.9",
            "Connection": "keep-alive",
        })

        _LTP_THREAD_LOCAL.session = session

    return session


def _load_bse_code_map():
    """Load SYMBOL -> BSE CODE mapping from BSEsecurity list.xlsx."""
    global _BSE_CODE_MAP

    if _BSE_CODE_MAP is not None:
        return _BSE_CODE_MAP

    with _BSE_CODE_MAP_LOCK:
        if _BSE_CODE_MAP is not None:
            return _BSE_CODE_MAP

        try:
            if not os.path.exists(BSE_MASTER_FILE):
                print(
                    f"[BSE LTP] Security master not found: "
                    f"{BSE_MASTER_FILE}"
                )
                _BSE_CODE_MAP = {}
                return _BSE_CODE_MAP

            df = pd.read_excel(BSE_MASTER_FILE)

            required = {"TckrSymb", "BSE CODE"}
            missing = required - set(df.columns)

            if missing:
                print(
                    f"[BSE LTP] Missing columns in security master: "
                    f"{sorted(missing)}"
                )
                _BSE_CODE_MAP = {}
                return _BSE_CODE_MAP

            mapping = {}

            for _, row in df.iterrows():
                symbol = str(row.get("TckrSymb") or "").strip().upper()
                code = str(row.get("BSE CODE") or "").strip()

                if not symbol or not code or symbol == "NAN":
                    continue

                try:
                    code = str(int(float(code)))
                except Exception:
                    code = code.strip()

                mapping[symbol] = code

            _BSE_CODE_MAP = mapping

            print(
                f"[BSE LTP] Security master loaded: "
                f"{len(mapping)} symbols"
            )

            return _BSE_CODE_MAP

        except Exception as exc:
            print(f"[BSE LTP] Security master error: {exc}")
            _BSE_CODE_MAP = {}
            return _BSE_CODE_MAP



def _get_yahoo_ltp(symbol, exchange):
    """Get latest available price from Yahoo Finance."""
    symbol = str(symbol or "").strip().upper()
    exchange = str(exchange or "").strip().upper()

    if not symbol:
        return None

    suffix = ".BO" if exchange == "BSE" else ".NS"
    yahoo_symbol = (
        symbol
        if symbol.endswith(".NS") or symbol.endswith(".BO")
        else symbol + suffix
    )

    session = _get_ltp_session()
    last_error = None

    for base_url in (
        "https://query2.finance.yahoo.com/v8/finance/chart/",
        "https://query1.finance.yahoo.com/v8/finance/chart/",
    ):
        try:
            response = session.get(
                base_url + quote(yahoo_symbol, safe=""),
                params={
                    "range": "1d",
                    "interval": "1m",
                    "includePrePost": "false",
                },
                timeout=2.2,
            )
            response.raise_for_status()

            payload = response.json()
            chart = payload.get("chart") or {}
            results = chart.get("result") or []

            if not results:
                last_error = chart.get("error") or "No Yahoo chart result"
                continue

            result = results[0] or {}
            meta = result.get("meta") or {}
            value = meta.get("regularMarketPrice")

            # Fallback: newest intraday close.
            if value in (None, "", "-"):
                indicators = result.get("indicators") or {}
                quotes = indicators.get("quote") or []
                if quotes:
                    for close_value in reversed(quotes[0].get("close") or []):
                        if close_value not in (None, "", "-"):
                            value = close_value
                            break

            if value not in (None, "", "-"):
                ltp = float(str(value).replace(",", "").strip())
                if ltp > 0:
                    return ltp

            last_error = "Yahoo returned no usable LTP"

        except Exception as exc:
            last_error = exc

    print(
        f"[MARKET LTP] {symbol} ({exchange or 'AUTO'}) "
        f"Yahoo failed: {last_error}"
    )
    return None



def _fetch_yahoo_market_quote(yahoo_symbol):
    """Fetch a live Yahoo quote, using chart data and quote API as fallbacks."""
    last_error = None
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36"}

    # Chart endpoint supplies current price and previous close for indices and stocks.
    for base_url in (
        "https://query2.finance.yahoo.com/v8/finance/chart/",
        "https://query1.finance.yahoo.com/v8/finance/chart/",
    ):
        try:
            response = _get_ltp_session().get(
                base_url + quote(yahoo_symbol, safe=""),
                params={"range": "1d", "interval": "1m", "includePrePost": "false"},
                timeout=8,
            )
            response.raise_for_status()
            payload = response.json()
            results = ((payload.get("chart") or {}).get("result") or [])
            if not results:
                last_error = (payload.get("chart") or {}).get("error") or "No chart quote data"
                continue
            meta = results[0].get("meta") or {}
            price = meta.get("regularMarketPrice")
            previous = meta.get("chartPreviousClose") or meta.get("previousClose")
            if price not in (None, ""):
                price = float(price)
                previous = float(previous) if previous not in (None, "") else price
                change = price - previous
                pct = (change / previous * 100.0) if previous else 0.0
                return {"price": price, "change": change, "pct": pct}
        except Exception as exc:
            last_error = exc

    # Yahoo's quote endpoint is an independent fallback, particularly useful for ^BSESN.
    try:
        response = _get_ltp_session().get(
            "https://query1.finance.yahoo.com/v7/finance/quote",
            params={"symbols": yahoo_symbol},
            headers=headers,
            timeout=8,
        )
        response.raise_for_status()
        items = (response.json().get("quoteResponse") or {}).get("result") or []
        if items:
            item = items[0]
            price = item.get("regularMarketPrice")
            previous = item.get("regularMarketPreviousClose") or item.get("regularMarketOpen")
            change = item.get("regularMarketChange")
            pct = item.get("regularMarketChangePercent")
            if price not in (None, ""):
                price = float(price)
                if change in (None, ""):
                    previous = float(previous) if previous not in (None, "") else price
                    change = price - previous
                if pct in (None, ""):
                    previous = float(previous) if previous not in (None, "") else price
                    pct = (float(change) / previous * 100.0) if previous else 0.0
                return {"price": price, "change": float(change), "pct": float(pct)}
    except Exception as exc:
        last_error = exc

    print(f"[MARKET PULSE] Yahoo quote failed for {yahoo_symbol}: {last_error}")
    return None


_NSE_MOVER_CACHE = {"gainers": {"at": 0, "rows": []}, "losers": {"at": 0, "rows": []}, "active": {"at": 0, "rows": []}}
_NSE_MOVER_LOCK = threading.Lock()
_NSE_SESSION_LOCK = threading.Lock()
_NSE_SESSION = None


def _nse_market_session(force_refresh=False):
    """Create/refresh an NSE session with homepage cookies and browser-like headers."""
    global _NSE_SESSION
    with _NSE_SESSION_LOCK:
        if _NSE_SESSION is not None and not force_refresh:
            return _NSE_SESSION
        sess = requests.Session()
        sess.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "en-IN,en;q=0.9",
            "Referer": "https://www.nseindia.com/market-data/top-gainers-losers",
            "X-Requested-With": "XMLHttpRequest",
            "Connection": "keep-alive",
        })
        # NSE checks cookies created by visiting its public pages before API calls.
        for page_url in (
            "https://www.nseindia.com/",
            "https://www.nseindia.com/market-data/top-gainers-losers",
        ):
            try:
                sess.get(page_url, timeout=8)
            except Exception as exc:
                print(f"[MARKET PULSE] NSE cookie warm-up failed for {page_url}: {exc}")
        _NSE_SESSION = sess
        return _NSE_SESSION


def _nse_rows_from_payload(payload):
    """Extract rows from NSE's changing JSON envelopes without losing allSec data."""
    if isinstance(payload, list):
        return [row for row in payload if isinstance(row, dict)]
    if not isinstance(payload, dict):
        return []

    # The variations endpoint normally returns seven named buckets. Prefer allSec
    # (the broad market list) rather than accidentally restricting to NIFTY only.
    all_sec = payload.get("allSec")
    if isinstance(all_sec, dict):
        rows = all_sec.get("data") or all_sec.get("rows") or all_sec.get("allSec")
        if isinstance(rows, list) and rows:
            return [row for row in rows if isinstance(row, dict)]
    elif isinstance(all_sec, list) and all_sec:
        return [row for row in all_sec if isinstance(row, dict)]

    # Most-active endpoints return a direct data array.
    direct = payload.get("data")
    if isinstance(direct, list) and direct:
        return [row for row in direct if isinstance(row, dict)]
    if isinstance(direct, dict):
        rows = direct.get("data") or direct.get("rows")
        if isinstance(rows, list) and rows:
            return [row for row in rows if isinstance(row, dict)]

    # If allSec is omitted by an NSE response variant, combine the available
    # market buckets and de-duplicate symbols instead of returning only NIFTY.
    combined = []
    seen = set()
    for key in ("NIFTY", "BANKNIFTY", "NIFTYNEXT50", "SecGtr20", "SecLwr20", "FOSec", "equities", "stocks"):
        value = payload.get(key)
        rows = value if isinstance(value, list) else (
            value.get("data") or value.get("rows") if isinstance(value, dict) else []
        )
        if isinstance(rows, list):
            for row in rows:
                if isinstance(row, dict):
                    symbol = str(row.get("symbol") or "").upper()
                    key_value = symbol or repr(sorted(row.items()))
                    if key_value not in seen:
                        seen.add(key_value)
                        combined.append(row)
    if combined:
        return combined

    # Last-resort recursive envelope handling for future NSE response wrappers.
    for value in payload.values():
        if isinstance(value, (dict, list)):
            rows = _nse_rows_from_payload(value)
            if rows:
                return rows
    return []


def _nse_number(row, *keys):
    for key in keys:
        value = row.get(key)
        if value not in (None, "", "-", "NA", "N/A"):
            try:
                return float(str(value).replace(",", "").replace("%", "").strip())
            except (TypeError, ValueError):
                continue
    return None


def _fetch_tradingview_market_movers(group, limit=5):
    """Fetch NSE market movers from TradingView's India scanner.

    This is used because NSE frequently returns HTTP 403 to cloud-hosted
    Render instances. The scanner is filtered to NSE-listed stocks and returns
    current market fields; no synthetic or locally generated prices are used.
    """
    if group not in ("gainers", "losers", "active"):
        return []

    url = "https://scanner.tradingview.com/india/scan"
    sort_by = "volume" if group == "active" else "change"
    sort_order = "desc" if group in ("gainers", "active") else "asc"
    payload = {
        "filter": [
            {"left": "exchange", "operation": "equal", "right": "NSE"},
            {"left": "type", "operation": "equal", "right": "stock"},
        ],
        "options": {"lang": "en"},
        "symbols": {"query": {"types": []}, "tickers": []},
        "columns": ["name", "description", "close", "change", "volume"],
        "sort": {"sortBy": sort_by, "sortOrder": sort_order},
        "range": [0, max(30, int(limit) * 6) - 1],
    }
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36",
        "Accept": "application/json, text/plain, */*",
        "Origin": "https://www.tradingview.com",
        "Referer": "https://www.tradingview.com/",
        "Content-Type": "application/json",
    }

    try:
        response = requests.post(url, json=payload, headers=headers, timeout=12)
        response.raise_for_status()
        body = response.json()
        rows = body.get("data") if isinstance(body, dict) else None
        normalized = []
        for item in rows or []:
            if not isinstance(item, dict):
                continue
            full_symbol = str(item.get("s") or "").strip().upper()
            if not full_symbol.startswith("NSE:"):
                continue
            symbol = full_symbol.split(":", 1)[1]
            if not symbol or not re.fullmatch(r"[A-Z0-9&._-]+", symbol):
                continue
            values = item.get("d") or []
            if len(values) < 5:
                continue
            try:
                price = float(values[2])
                pct = float(values[3])
                volume = float(values[4] or 0)
            except (TypeError, ValueError):
                continue
            if price <= 0 or (group == "gainers" and pct <= 0) or (group == "losers" and pct >= 0):
                continue
            if volume >= 10000000:
                volume_text = f"{volume / 10000000:.2f} Cr"
            elif volume >= 100000:
                volume_text = f"{volume / 100000:.2f} L"
            else:
                volume_text = f"{int(volume):,}"
            normalized.append({
                "symbol": symbol,
                "name": str(values[1] or values[0] or symbol),
                "price": price,
                "pct": pct,
                "vol": volume_text,
                "volume_raw": volume,
            })

        if group == "gainers":
            normalized.sort(key=lambda row: row["pct"], reverse=True)
        elif group == "losers":
            normalized.sort(key=lambda row: row["pct"])
        else:
            normalized.sort(key=lambda row: row["volume_raw"], reverse=True)
        return normalized[:limit]
    except Exception as exc:
        print(f"[MARKET PULSE] TradingView {group} fallback failed: {exc}")
        return []


def _fetch_yahoo_market_movers(group, limit=5):
    """Secondary fallback using Yahoo Finance's India-region screener.

    Yahoo screener responses can omit NSE symbols depending on their regional
    coverage, so TradingView is tried first by the Market Pulse fetcher.
    """
    screener_ids = {
        "gainers": "day_gainers",
        "losers": "day_losers",
        "active": "most_actives",
    }
    screener_id = screener_ids.get(group)
    if not screener_id:
        return []

    url = "https://query1.finance.yahoo.com/v1/finance/screener/predefined/saved"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0 Safari/537.36",
        "Accept": "application/json, text/plain, */*",
    }
    try:
        response = _get_ltp_session().get(
            url,
            params={
                "formatted": "false", "lang": "en-IN", "region": "IN",
                "scrIds": screener_id, "count": max(5, int(limit) * 3), "start": 0,
            },
            headers=headers,
            timeout=10,
        )
        response.raise_for_status()
        payload = response.json()
        results = ((payload.get("finance") or {}).get("result") or [])
        quotes = (results[0].get("quotes") or []) if results else []
        normalized = []
        for row in quotes:
            if not isinstance(row, dict):
                continue
            raw_symbol = str(row.get("symbol") or "").strip().upper()
            if not raw_symbol.endswith(".NS"):
                continue
            symbol = raw_symbol[:-3]
            try:
                price = float(row.get("regularMarketPrice"))
                pct = float(row.get("regularMarketChangePercent"))
                volume = float(row.get("regularMarketVolume") or 0)
            except (TypeError, ValueError):
                continue
            if price <= 0 or (group == "gainers" and pct <= 0) or (group == "losers" and pct >= 0):
                continue
            if volume >= 10000000:
                volume_text = f"{volume / 10000000:.2f} Cr"
            elif volume >= 100000:
                volume_text = f"{volume / 100000:.2f} L"
            else:
                volume_text = f"{int(volume):,}"
            normalized.append({
                "symbol": symbol,
                "name": str(row.get("shortName") or row.get("longName") or symbol),
                "price": price, "pct": pct, "vol": volume_text, "volume_raw": volume,
            })
        if group == "gainers":
            normalized.sort(key=lambda row: row["pct"], reverse=True)
        elif group == "losers":
            normalized.sort(key=lambda row: row["pct"])
        else:
            normalized.sort(key=lambda row: row["volume_raw"], reverse=True)
        return normalized[:limit]
    except Exception as exc:
        print(f"[MARKET PULSE] Yahoo {group} fallback failed: {exc}")
        return []


def _fetch_nse_market_movers(group, limit=5):
    """Fetch live NSE movers, avoiding NSE's cloud-blocked API (HTTP 403).

    TradingView's India scanner is the primary source. Yahoo Finance is a
    secondary fallback. Recent genuine results are cached briefly to reduce
    provider traffic; if both sources fail, return an empty list rather than
    inventing market data.
    """
    now = time.time()
    with _NSE_MOVER_LOCK:
        cached = _NSE_MOVER_CACHE.get(group, {})
        if cached.get("rows") and now - cached.get("at", 0) < 20:
            return list(cached["rows"][:limit])

    if group not in ("gainers", "losers", "active"):
        return []

    # Primary alternative source: TradingView India scanner, filtered to NSE.
    rows = _fetch_tradingview_market_movers(group, limit)
    source = "TradingView India"

    # Secondary alternative: Yahoo Finance India screener.
    if not rows:
        rows = _fetch_yahoo_market_movers(group, limit)
        source = "Yahoo Finance India"

    if rows:
        with _NSE_MOVER_LOCK:
            _NSE_MOVER_CACHE[group] = {"at": now, "rows": rows}
        print(f"[MARKET PULSE] {group}: received {len(rows)} live NSE rows from {source}")
        return rows

    # Short stale-data grace period only; never label stale values as newly live.
    with _NSE_MOVER_LOCK:
        cached = _NSE_MOVER_CACHE.get(group, {})
        if cached.get("rows") and now - cached.get("at", 0) < 180:
            print(f"[MARKET PULSE] {group}: returning cached provider data during source outage")
            return list(cached["rows"][:limit])
    print(f"[MARKET PULSE] No live NSE {group} data available from TradingView or Yahoo")
    return []


# Live business-news RSS aggregation for the Admin dashboard ticker.
_MARKET_NEWS_CACHE = {"at": 0, "news": []}
_MARKET_NEWS_LOCK = threading.Lock()
_MARKET_NEWS_FEEDS = [
    ("CNBC TV18", "https://www.cnbctv18.com/commonfeeds/v1/cne/rss/market.xml"),
    ("ZEE BUSINESS", "https://www.zeebiz.com/latest.xml"),
    ("NDTV PROFIT", "https://prod-qt-images.s3.amazonaws.com/production/bloombergquint/feed.xml"),
]


def _market_news_feed_items(source, feed_url, limit=8):
    """Read a publisher RSS/Atom feed and return headline-only items with attribution."""
    response = requests.get(
        feed_url,
        headers={"User-Agent": "Mozilla/5.0 (compatible; LMSMarketNews/1.0)", "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml"},
        timeout=9,
    )
    response.raise_for_status()
    root = ET.fromstring(response.content)
    rows = []
    # Supports RSS (<item>) and Atom (<entry>) feeds, including namespaced Atom.
    entries = root.findall('.//item')
    if not entries:
        entries = [node for node in root.iter() if node.tag.rsplit('}', 1)[-1] == 'entry']
    for entry in entries:
        fields = {}
        for child in list(entry):
            fields[child.tag.rsplit('}', 1)[-1].lower()] = (child.text or '').strip()
        title = fields.get('title', '').strip()
        link = fields.get('link', '').strip()
        if not link:
            for child in list(entry):
                if child.tag.rsplit('}', 1)[-1].lower() == 'link':
                    link = child.attrib.get('href', '') or (child.text or '').strip()
                    if link:
                        break
        if title:
            rows.append({"source": source, "text": title[:260], "url": link})
        if len(rows) >= limit:
            break
    return rows


@app.route("/api/market-news", methods=["GET"])
def market_news_api():
    """Return recent headlines from CNBC TV18, Zee Business and NDTV Profit RSS."""
    if not _get_supervisor(session.get("supervisor_id")):
        return jsonify({"success": False, "message": "Login required."}), 401

    now = time.time()
    with _MARKET_NEWS_LOCK:
        if _MARKET_NEWS_CACHE["news"] and now - _MARKET_NEWS_CACHE["at"] < 45:
            return jsonify({"success": True, "news": _MARKET_NEWS_CACHE["news"], "cached": True})

    import concurrent.futures
    news = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
        jobs = [executor.submit(_market_news_feed_items, source, url, 8) for source, url in _MARKET_NEWS_FEEDS]
        for (source, _), job in zip(_MARKET_NEWS_FEEDS, jobs):
            try:
                news.extend(job.result(timeout=11))
            except Exception as exc:
                print(f"[MARKET NEWS] {source} feed unavailable: {exc}")

    # Keep provider headlines in a predictable source mix; never substitute invented copy.
    if news:
        with _MARKET_NEWS_LOCK:
            _MARKET_NEWS_CACHE.update({"at": now, "news": news[:24]})
        return jsonify({"success": True, "news": news[:24], "cached": False})

    with _MARKET_NEWS_LOCK:
        cached = list(_MARKET_NEWS_CACHE.get("news") or [])
    return jsonify({"success": bool(cached), "news": cached, "stale": bool(cached)}), (200 if cached else 503)


@app.route("/api/market-pulse", methods=["GET"])
def market_pulse_api():
    """Return live index and requested sidebar stock quotes; read-only endpoint."""
    supervisor_id = session.get("supervisor_id")
    if not _get_supervisor(supervisor_id):
        return jsonify({"success": False, "message": "Login required."}), 401

    requested = []
    for raw_symbol in request.args.get("symbols", "").split(","):
        symbol = re.sub(r"[^A-Z0-9&._-]", "", raw_symbol.strip().upper())
        if symbol and symbol not in requested:
            requested.append(symbol)
    # Keep this endpoint bounded even if a client supplies an unusually long list.
    requested = requested[:30]

    yahoo_symbols = {
        "nifty": "^NSEI",
        "sensex": "^BSESN",
    }
    for symbol in requested:
        yahoo_symbols[symbol] = symbol if symbol.endswith((".NS", ".BO")) else symbol + ".NS"

    quotes = {}
    movers = {"gainers": [], "losers": [], "active": []}
    import concurrent.futures
    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as executor:
        quote_futures = {
            executor.submit(_fetch_yahoo_market_quote, ticker): key
            for key, ticker in yahoo_symbols.items()
        }
        mover_futures = {
            executor.submit(_fetch_nse_market_movers, group, 5): group
            for group in ("gainers", "losers", "active")
        }
        for future in concurrent.futures.as_completed(quote_futures):
            key = quote_futures[future]
            try:
                quote_data = future.result()
                if quote_data:
                    quotes[key] = quote_data
            except Exception as exc:
                print(f"[MARKET PULSE] Quote worker failed for {key}: {exc}")
        for future in concurrent.futures.as_completed(mover_futures):
            group = mover_futures[future]
            try:
                movers[group] = future.result() or []
            except Exception as exc:
                print(f"[MARKET PULSE] {group} worker failed: {exc}")

    # Return partial data as well: NSE movers must still reach the browser even
    # when Yahoo temporarily fails to quote NIFTY/SENSEX (or vice versa).
    response = jsonify({
        "success": True,
        "data": {
            "nifty": quotes.get("nifty"),
            "sensex": quotes.get("sensex"),
            "quotes": {k: v for k, v in quotes.items() if k not in ("nifty", "sensex")},
            "gainers": movers["gainers"],
            "losers": movers["losers"],
            "active": movers["active"],
            "updated_at": datetime.now().isoformat(),
        },
    })
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response


def _get_bse_ltp_only(symbol):
    """BSE price through Yahoo .BO."""
    return _get_yahoo_ltp(symbol, "BSE")


def _get_nse_ltp_only(symbol):
    """NSE price through Yahoo .NS."""
    return _get_yahoo_ltp(symbol, "NSE")


def _get_exchange_ltp(symbol, exchange):
    """
    Preserve original exchange preference/fallback:
    BSE -> BSE first, NSE fallback
    NSE -> NSE first, BSE fallback
    Unknown -> BSE first, NSE fallback
    """
    symbol = str(symbol or "").strip().upper()
    exchange = str(exchange or "").strip().upper()

    if not symbol:
        return None

    if exchange == "BSE" or not exchange:
        ltp = _get_bse_ltp_only(symbol)
        if ltp is not None:
            return ltp
        ltp = _get_nse_ltp_only(symbol)
        if ltp is not None:
            print(f"[LTP] {symbol}: NSE fallback = {ltp:.2f}")
        return ltp

    if exchange == "NSE":
        ltp = _get_nse_ltp_only(symbol)
        if ltp is not None:
            return ltp
        ltp = _get_bse_ltp_only(symbol)
        if ltp is not None:
            print(f"[LTP] {symbol}: BSE fallback = {ltp:.2f}")
        return ltp

    ltp = _get_bse_ltp_only(symbol)
    if ltp is not None:
        return ltp
    return _get_nse_ltp_only(symbol)


def _fetch_one_ltp(item):
    """Worker function for parallel market-data fetching."""
    key, symbol, exchange = item
    try:
        return key, _get_exchange_ltp(symbol, exchange)
    except Exception as exc:
        print(
            f"[LTP] Fetch error for {symbol} "
            f"({exchange}): {exc}"
        )
        return key, None


def _update_one_holding_ltp(item):
    """Worker function for one Supabase/PostgreSQL holding update."""
    row, ltp = item

    try:
        quantity = float(row.get("quantity") or 0)
        buy_price = float(row.get("buy_price") or 0)

        market_value = quantity * ltp
        pnl = (ltp - buy_price) * quantity

        (
            supabase.table("holdings")
            .update({
                "ltp": ltp,
                "market_value": market_value,
                "pnl": pnl,
            })
            .eq("id", row.get("id"))
            .execute()
        )

        return True

    except Exception as exc:
        symbol = str(row.get("symbol") or "").strip().upper()
        print(f"[LTP] Database update failed for {symbol}: {exc}")
        return False


def _refresh_bse_ltp_once():
    """
    Refresh live LTP and MTM for ALL holdings.

    Improvements over the old updater:
      1. BSE holdings are handled as BSE.
      2. NSE holdings are handled as NSE.
      3. BSE/NSE fallback is still available.
      4. Unique symbols are fetched only once per cycle.
      5. Price requests run in parallel.
      6. Database updates run in parallel.
      7. Existing Product / MTF / NORMAL values are untouched.
      8. The cycle does not unnecessarily wait another full
         5 seconds after a slow refresh.
    """
    if supabase is None:
        return 0

    cycle_start = time.time()

    try:
        result = (
            supabase.table("holdings")
            .select(
                "id,symbol,exchange,quantity,buy_price"
            )
            .execute()
        )

        rows = result.data or []

        if not rows:
            print("[LTP] No holdings found.")
            return 0

        # ----------------------------------------------------
        # STEP 1: Build unique symbol/exchange list
        # ----------------------------------------------------
        unique_symbols = {}

        valid_rows = []

        for row in rows:
            symbol = str(
                row.get("symbol") or ""
            ).strip().upper()

            exchange = str(
                row.get("exchange") or ""
            ).strip().upper()

            if not symbol:
                continue

            # Preserve current behaviour:
            # blank exchange is treated as BSE.
            if not exchange:
                exchange = "BSE"

            key = (exchange, symbol)

            unique_symbols[key] = (
                symbol,
                exchange,
            )

            valid_rows.append(row)

        if not unique_symbols:
            return 0

        # ----------------------------------------------------
        # STEP 2: FETCH ALL UNIQUE PRICES IN PARALLEL
        # ----------------------------------------------------
        price_cache = {}

        print(
            f"[LTP] Starting price refresh: "
            f"{len(valid_rows)} holdings / "
            f"{len(unique_symbols)} unique symbols"
        )

        import concurrent.futures

        fetch_items = [
            (key, symbol, exchange)
            for key, (symbol, exchange)
            in unique_symbols.items()
        ]

        with concurrent.futures.ThreadPoolExecutor(
            max_workers=LTP_FETCH_WORKERS
        ) as executor:

            futures = [
                executor.submit(
                    _fetch_one_ltp,
                    item
                )
                for item in fetch_items
            ]

            for future in concurrent.futures.as_completed(
                futures
            ):
                try:
                    key, ltp = future.result()

                    if ltp is not None and ltp > 0:
                        price_cache[key] = ltp

                except Exception as exc:
                    print(
                        f"[LTP] Price worker error: {exc}"
                    )

        if not price_cache:
            print(
                "[LTP] No live prices received "
                "this cycle."
            )
            return 0

        # ----------------------------------------------------
        # STEP 3: PREPARE HOLDING UPDATES
        # ----------------------------------------------------
        update_items = []

        for row in valid_rows:
            symbol = str(
                row.get("symbol") or ""
            ).strip().upper()

            exchange = str(
                row.get("exchange") or ""
            ).strip().upper()

            if not exchange:
                exchange = "BSE"

            key = (exchange, symbol)

            ltp = price_cache.get(key)

            if ltp is None:
                continue

            update_items.append(
                (row, ltp)
            )

        # ----------------------------------------------------
        # STEP 4: UPDATE DATABASE (FAST BATCHED / PARALLEL)
        # ----------------------------------------------------
        updated_count = 0

        if update_items:
            if DATABASE_URL:
                try:
                    import psycopg2
                    from psycopg2.extras import execute_values
                    pool = _get_postgres_connection_pool(DATABASE_URL)
                    con = pool.getconn()
                    try:
                        batch_rows = [
                            (
                                int(row.get("id")),
                                float(ltp),
                                float(row.get("quantity") or 0) * float(ltp),
                                (float(ltp) - float(row.get("buy_price") or 0)) * float(row.get("quantity") or 0),
                            )
                            for row, ltp in update_items
                            if row.get("id") is not None
                        ]
                        if batch_rows:
                            with con.cursor() as cur:
                                execute_values(
                                    cur,
                                    """
                                    UPDATE "holdings" AS h
                                    SET "ltp" = v.ltp::numeric,
                                        "market_value" = v.market_value::numeric,
                                        "pnl" = v.pnl::numeric
                                    FROM (VALUES %s) AS v(id, ltp, market_value, pnl)
                                    WHERE h."id" = v.id::bigint
                                    """,
                                    batch_rows,
                                    page_size=500,
                                )
                            con.commit()
                            updated_count = len(batch_rows)
                    finally:
                        try:
                            con.rollback()
                        except Exception:
                            pass
                        pool.putconn(con)
                except Exception as exc:
                    print(f"[LTP] Batch Postgres update fallback: {exc}")
                    updated_count = 0

            if updated_count == 0:
                with concurrent.futures.ThreadPoolExecutor(
                    max_workers=LTP_DB_WORKERS
                ) as executor:

                    futures = [
                        executor.submit(
                            _update_one_holding_ltp,
                            item
                        )
                        for item in update_items
                    ]

                    for future in concurrent.futures.as_completed(
                        futures
                    ):
                        try:
                            if future.result():
                                updated_count += 1
                        except Exception as exc:
                            print(
                                f"[LTP] Database worker error: "
                                f"{exc}"
                            )

        failed_prices = len(unique_symbols) - len(price_cache)

        elapsed = time.time() - cycle_start

        print(
            f"[LTP] Refresh complete: "
            f"{updated_count}/{len(valid_rows)} holdings updated | "
            f"{len(price_cache)}/{len(unique_symbols)} prices received | "
            f"{failed_prices} price failures | "
            f"{elapsed:.2f}s"
        )

        return updated_count

    except Exception as exc:
        print(
            f"[LTP] Refresh error: {exc}"
        )
        traceback.print_exc()
        return 0


def _bse_ltp_worker():
    """
    Background worker for continuous BSE/NSE LTP updates.

    The next cycle starts after the configured interval,
    but a slow cycle is NOT followed by another unnecessary
    full interval.
    """
    print(
        "[LTP] BSE/NSE background updater started."
    )

    while True:
        cycle_start = time.time()

        try:
            _refresh_bse_ltp_once()

        except Exception as exc:
            print(
                f"[LTP] Worker error: {exc}"
            )

        # Keep approximately 5-second cycle spacing
        # whenever the refresh itself finishes faster.
        elapsed = time.time() - cycle_start
        sleep_for = max(
            0,
            BSE_LTP_UPDATE_INTERVAL - elapsed
        )

        if sleep_for > 0:
            time.sleep(sleep_for)


_LTP_PROCESS_LOCK_PATH = "/tmp/lms_portfolio_ltp_updater.lock"
_LTP_PROCESS_LOCK_HANDLE = None


def _start_bse_ltp_updater():
    """
    Start exactly one LTP updater process on a Render instance.

    This changes only the LTP updater startup behavior. All portfolio,
    database, calculation, and UI logic remains unchanged.

    Render/Gunicorn can run multiple Python worker processes. The old
    startup code created one 5-second LTP thread in every process.
    A small OS file lock makes one process the LTP leader.
    """
    global _LTP_PROCESS_LOCK_HANDLE

    try:
        lock_handle = open(
            _LTP_PROCESS_LOCK_PATH,
            "a+",
            encoding="utf-8",
        )

        try:
            fcntl.flock(
                lock_handle.fileno(),
                fcntl.LOCK_EX | fcntl.LOCK_NB,
            )
        except BlockingIOError:
            # Another Render worker already owns the LTP updater.
            lock_handle.close()

            print(
                "[LTP] Updater already running in another "
                "Render worker; this process will not start "
                "a duplicate updater."
            )
            return

        # Keep the handle alive for the lifetime of this process.
        _LTP_PROCESS_LOCK_HANDLE = lock_handle

        worker = threading.Thread(
            target=_bse_ltp_worker,
            name="BSE-LTP-Updater",
            daemon=True,
        )

        worker.start()

        print(
            "[LTP] BSE/NSE updater thread started "
            "(single Render worker)."
        )

    except Exception as exc:
        print(
            f"[LTP] Could not start updater: {exc}"
        )


_start_bse_ltp_updater()

def _prewarm_symbol_metadata():
    if supabase is None:
        return
    try:
        time.sleep(3)
        res = supabase.table("holdings").select("id,symbol,industry,market_cap").execute()
        rows = res.data or []
        syms = [str(r.get("symbol") or "").strip().upper() for r in rows if r.get("symbol")]
        _resolve_symbols_metadata_parallel(syms)
        # Persist resolved industry & market_cap into Supabase holdings rows that are still Unclassified
        by_sym_updates = {}
        for r in rows:
            sym = str(r.get("symbol") or "").strip().upper()
            if not sym:
                continue
            cur_ind = str(r.get("industry") or "").strip()
            cur_cap = str(r.get("market_cap") or "").strip()
            if (not cur_ind or cur_ind == "Unclassified") or (not cur_cap or cur_cap == "Unclassified"):
                ind_val, cap_val = _classify_symbol_fast(sym, allow_remote=True)
                if ind_val != "Unclassified" or cap_val != "Unclassified":
                    by_sym_updates[sym] = (ind_val, cap_val)
        for sym, (ind_val, cap_val) in by_sym_updates.items():
            try:
                supabase.table("holdings").update({"industry": ind_val, "market_cap": cap_val}).eq("symbol", sym).execute()
            except Exception:
                pass
        print(f"[META] Pre-warmed & synced industry/market-cap for {len(set(syms))} symbols ({len(by_sym_updates)} updated in DB).")
    except Exception as exc:
        print(f"[META] Pre-warm warning: {exc}")

threading.Thread(target=_prewarm_symbol_metadata, name="Meta-Prewarm", daemon=True).start()

# -------------------------
# Daily trade report
# -------------------------

# -------------------------
# Daily trade report
# -------------------------

def _prepare_holdings(rows):
    """Convert the daily report into the NEW current portfolio snapshot.

    Only strictly positive open Net Qty rows become holdings.
    Zero/negative Net Qty rows remain visible in the report preview but are
    NEVER inserted into holdings. This is important for sell-only rows such
    as Client 1201N99, where Net Qty can be -100 after a complete sale.
    """
    holdings, display_rows = [], []
    for row in rows:
        client_id = _clean_client_id(row.get("CId"))
        symbol = str(row.get("Symbol") or "").strip().upper()
        product = str(row.get("Prod") or "").strip().upper()
        if not client_id or not symbol:
            continue

        buy_qty = _clean_number(row.get("BQty"))
        sell_qty = _clean_number(row.get("SQty"))
        report_nqty = row.get("NQty")
        net_qty = buy_qty - sell_qty if pd.isna(report_nqty) else _clean_number(report_nqty)

        report_navg = row.get("NAvg")
        buy_avg = (_clean_number(report_navg)
                   if not pd.isna(report_navg) and _clean_number(report_navg) != 0
                   else _clean_number(row.get("BAvg")))

        # Keep every meaningful report row for the preview, including sold/closed
        # rows. They are report history, not active portfolio holdings.
        display_rows.append({
            "date": row.get("Date"), "client_id": client_id, "symbol": symbol, "product": product,
            "buy_qty": buy_qty, "buy_avg": buy_avg, "sell_qty": sell_qty,
            "sell_avg": _clean_number(row.get("SAvg")), "net_qty": net_qty, "net_avg": buy_avg,
            "pnl": _clean_number(row.get("Total Profit/Loss"))
        })

        # CRITICAL: negative or zero positions are closed/not-open positions.
        # Never create a negative holding in Supabase.
        if net_qty <= 0:
            continue

        # F&O/index positions: LTP = Buy Price. Equity starts at Buy Price until a live LTP feed is connected.
        ltp = buy_avg
        exchange = "NSE" if _is_fno(symbol, product) else "BSE"
        holdings.append({
            "client_id": client_id, "symbol": symbol, "exchange": exchange,
            "quantity": net_qty, "buy_price": buy_avg, "ltp": ltp,
            "market_value": net_qty * ltp, "pnl": (ltp - buy_avg) * net_qty,
            "__product": product
        })
    return holdings, display_rows


def _read_trade_excel(uploaded):
    workbook = pd.ExcelFile(uploaded)
    dataframe = None
    sheet_name = None
    for sheet in workbook.sheet_names:
        candidate = pd.read_excel(workbook, sheet_name=sheet)
        if not candidate.empty:
            dataframe, sheet_name = candidate, sheet
            break
    if dataframe is None:
        raise ValueError("The Excel file does not contain any data rows.")

    original_columns = list(dataframe.columns)
    normalized = {str(c).strip().lower().replace(" ", "").replace("_", ""): c for c in original_columns}
    aliases = {
        "cid": ["cid", "clientid"], "symbol": ["symbol"], "prod": ["prod", "product"],
        "bqty": ["bqty", "buyqty", "buyquantity"], "bavg": ["bavg", "buyavg", "buyprice"],
        "sqty": ["sqty", "sellqty", "sellquantity"], "savg": ["savg", "sellavg", "sellprice"],
        "nqty": ["nqty", "netqty", "netquantity"], "navg": ["navg", "netavg"], "date": ["date"],
        "pnl": ["totalprofit/loss", "totalprofitloss", "p/l", "pl", "profitloss"]
    }
    column_map = {}
    for logical, choices in aliases.items():
        for alias in choices:
            if alias in normalized:
                column_map[logical] = normalized[alias]
                break
    missing = [x for x in ["cid", "symbol", "prod", "bqty", "bavg"] if x not in column_map]
    if missing:
        raise ValueError("Missing required columns: " + ", ".join(missing) + ". Found: " + ", ".join(map(str, original_columns)))

    internal = pd.DataFrame()
    for logical in aliases:
        internal[logical] = dataframe[column_map[logical]] if logical in column_map else pd.NA
    internal = internal.rename(columns={
        "cid": "CId", "symbol": "Symbol", "prod": "Prod", "bqty": "BQty", "bavg": "BAvg",
        "sqty": "SQty", "savg": "SAvg", "nqty": "NQty", "navg": "NAvg", "date": "Date", "pnl": "Total Profit/Loss"
    })
    return sheet_name, internal.to_dict("records")


@app.route("/trade-report")
def trade_report():
    return render_template("trade_report.html", trade_rows=last_trade_rows, upload_info=last_upload_info)



def _daily_bucket(product: str) -> str:
    """Daily matching bucket: ONLY MTF is separate; everything else is NORMAL."""
    p = str(product or "").strip().upper()
    if p == "MTF":
        return "MTF"
    return "NORMAL"


def _daily_number(value, field: str, row_number: int, allow_blank=True) -> float:
    try:
        if value is None or (pd.isna(value) and not isinstance(value, str)) or str(value).strip() == "":
            if allow_blank:
                return 0.0
            raise ValueError(f"Row {row_number}: missing {field}")
    except TypeError:
        pass
    try:
        number = float(value)
    except Exception as exc:
        raise ValueError(f"Row {row_number}: invalid {field}: {value!r}") from exc
    if number < 0:
        raise ValueError(f"Row {row_number}: negative {field}: {number}")
    return number


def _daily_parse_trades(raw_rows):
    """
    Adapt the legacy V3 Daily Trade Updater rules to Supabase.

    Important: the broker file is a daily summary and has no Portfolio ID.
    Therefore Daily Trade SELL matching is Client + Symbol + Product Bucket,
    exactly like the supplied legacy updater.
    """
    trades = []
    for row_number, row in enumerate(raw_rows, start=2):
        client = _clean_client_id(row.get("CId"))
        symbol = str(row.get("Symbol") or "").strip().upper()
        product = str(row.get("Prod") or "").strip().upper()
        if not client or not symbol or not product:
            raise ValueError(f"Daily report row {row_number}: missing Client/Symbol/Product.")

        bucket = _daily_bucket(product)
        trade_date = _clean_trade_date(row.get("Date"))
        if not trade_date:
            raise ValueError(f"Daily report row {row_number}: missing or invalid Date.")
        buy_qty = _daily_number(row.get("BQty"), "BQty", row_number)
        sell_qty = _daily_number(row.get("SQty"), "SQty", row_number)
        buy_price_raw = row.get("BAvg")
        sell_price_raw = row.get("SAvg")

        if buy_qty > 0 and (buy_price_raw is None or str(buy_price_raw).strip() == ""):
            raise ValueError(f"Daily report row {row_number}: BUY quantity exists but BAvg is missing.")
        if sell_qty > 0 and (sell_price_raw is None or str(sell_price_raw).strip() == ""):
            raise ValueError(f"Daily report row {row_number}: SELL quantity exists but SAvg is missing.")

        buy_price = float(buy_price_raw) if buy_price_raw not in (None, "") else None
        sell_price = float(sell_price_raw) if sell_price_raw not in (None, "") else None

        trades.append({
            "source_row": row_number,
            "date": trade_date,
            "client": client,
            "symbol": symbol,
            "product": product,
            "bucket": bucket,
            "buy_qty": buy_qty,
            "buy_price": buy_price,
            "sell_qty": sell_qty,
            "sell_price": sell_price,
        })

    if not trades:
        raise ValueError("Daily report contains no trade data.")
    return trades


def _holding_stored_product(h, product_map=None):
    """Return product only when it is actually stored, else None.

    The Daily Trade Report processes the entire holdings snapshot.  Re-reading
    holding_products.json once per holding is unnecessary and can become a
    bottleneck on Render.  Callers that already have the map should pass it in.
    """
    direct = h.get("product")
    if direct not in (None, ""):
        return str(direct).strip().upper()

    pm = product_map if product_map is not None else _load_product_map()
    for key in (
        str(h.get("id") or "").strip(),
        "P:" + str(h.get("portfolio_id") or "").strip(),
    ):
        if key and key != "P:" and key in pm:
            value = str(pm.get(key) or "").strip().upper()
            if value:
                return value
    return None


def _daily_prepare_display(raw_rows):
    """Create the report preview, including zero/negative net-flow rows."""
    display_rows = []
    for row in raw_rows:
        client_id = _clean_client_id(row.get("CId"))
        symbol = str(row.get("Symbol") or "").strip().upper()
        raw_product = str(row.get("Prod") or "").strip().upper()
        product = "MTF" if raw_product == "MTF" else ("NORMAL" if raw_product else "")
        buy_qty = _clean_number(row.get("BQty"))
        sell_qty = _clean_number(row.get("SQty"))
        net_qty = buy_qty - sell_qty
        buy_avg = _clean_number(row.get("BAvg"))
        if not client_id or not symbol:
            continue
        display_rows.append({
            "date": row.get("Date"),
            "client_id": client_id,
            "symbol": symbol,
            "product": product,
            "buy_qty": buy_qty,
            "buy_avg": buy_avg,
            "sell_qty": sell_qty,
            "sell_avg": _clean_number(row.get("SAvg")),
            "net_qty": net_qty,
            "net_avg": buy_avg if buy_avg else 0.0,
            "pnl": _clean_number(row.get("Total Profit/Loss")),
        })
    return display_rows


def _daily_build_result(existing_rows, trades, product_map=None):
    """
    Compute the final active portfolio in memory before any Supabase write.

    Legacy rules reproduced:
      * BUY creates a new lot.
      * Same Client+Symbol+Bucket+BUY PRICE BUYs are aggregated into one new lot.
      * Different BUY prices remain separate lots.
      * SELL ignores Portfolio ID because broker report has none.
      * SELL consumes matching lots by LOWEST BUY PRICE FIRST.
      * Different Client / Symbol / Bucket never cross.
      * SELL with no matching lot is ignored.
      * Excess SELL is ignored.
      * Zero quantity rows are deleted/not retained.
    """
    # Reuse one product-map snapshot for the whole calculation.  This avoids
    # opening/reading the JSON map once for every holding row.
    if product_map is None:
        product_map = _load_product_map()

    # Determine whether the existing row's product is explicit.
    pair_buckets = {}
    for trade in trades:
        pair_buckets.setdefault((trade["client"], trade["symbol"]), set()).add(trade["bucket"])

    lots = []
    for h in existing_rows:
        qty = _clean_number(h.get("quantity"))
        if qty <= 1e-9:
            continue
        client = _clean_client_id(h.get("client_id"))
        symbol = str(h.get("symbol") or "").strip().upper()
        stored_product = _holding_stored_product(h, product_map)
        if stored_product:
            bucket = _daily_bucket(stored_product)
            # Daily Portfolio Product is intentionally normalized:
            # ONLY MTF is distinct; every other product is displayed/stored as NORMAL.
            product = bucket
        else:
            candidate = pair_buckets.get((client, symbol), set())
            # Legacy updater backfills only when unambiguous; otherwise it leaves
            # the legacy blank bucket effectively NORMAL.
            bucket = next(iter(candidate)) if len(candidate) == 1 else "NORMAL"
            product = bucket
        lots.append({
            "db": True,
            "id": h.get("id"),
            "portfolio_id": h.get("portfolio_id"),
            "client": client,
            "symbol": symbol,
            "bucket": bucket,
            "product": product,
            "qty": qty,
            "buy_price": _clean_number(h.get("buy_price")),
            "ltp": _clean_number(h.get("ltp"), _clean_number(h.get("buy_price"))),
            "market_value": _clean_number(h.get("market_value")),
            "pnl": _clean_number(h.get("pnl")),
            "trade_date": h.get("trade_date"),
            "delete": False,
            "changed": False,
        })

    stats = {
        "trades_read": len(trades),
        "buy_rows": sum(t["buy_qty"] > 0 for t in trades),
        "sell_rows": sum(t["sell_qty"] > 0 for t in trades),
        "net_zero": 0,
        "lots_created": 0,
        "sell_allocations": 0,
        "partial_closes": 0,
        "fully_closed": 0,
        "rows_deleted": 0,
        "sell_excess_ignored": 0,
        "sell_ignored_no_buy": 0,
        "realised": 0.0,
    }

    aggregated_buys = {}
    sell_flows = []

    # EXACT LEGACY ORDER: first understand every row as a net flow,
    # then create/aggregate BUY lots, then process SELL flows.
    for trade in trades:
        buy_qty = trade["buy_qty"]
        sell_qty = trade["sell_qty"]
        net = buy_qty - sell_qty

        if abs(net) < 1e-9:
            if buy_qty > 0:
                stats["net_zero"] += 1
            continue

        if net > 0:
            price_key = round(float(trade["buy_price"]), 10)
            key = (trade["client"], trade["symbol"], trade["bucket"], price_key)
            if key not in aggregated_buys:
                aggregated_buys[key] = {
                    "client": trade["client"],
                    "symbol": trade["symbol"],
                    "bucket": trade["bucket"],
                    "product": trade["bucket"],
                    "qty": float(net),
                    "buy_price": float(trade["buy_price"]),
                    "date": trade["date"],
                    "source_rows": [trade["source_row"]],
                }
            else:
                aggregated_buys[key]["qty"] += float(net)
                aggregated_buys[key]["source_rows"].append(trade["source_row"])
        else:
            sell_flows.append(trade | {"effective_sell_qty": -net})

    # BUYs are created BEFORE SELLs, so same-day BUY + SELL can interact.
    new_lots = []
    for buy in aggregated_buys.values():
        new_lots.append({
            "db": False,
            "id": None,
            "portfolio_id": None,  # DB generates the authoritative Portfolio ID.
            "client": buy["client"],
            "symbol": buy["symbol"],
            "bucket": buy["bucket"],
            "product": buy["product"],
            "qty": float(buy["qty"]),
            "buy_price": float(buy["buy_price"]),
            "ltp": float(buy["buy_price"]),
            "market_value": float(buy["qty"]) * float(buy["buy_price"]),
            "pnl": 0.0,
            "trade_date": buy["date"],
            "delete": False,
            "changed": False,
            "buy_date": buy["date"],
            "source_rows": buy["source_rows"],
        })
        stats["lots_created"] += 1

    lots.extend(new_lots)

    # SELL: lowest BUY price first, never FIFO and never Portfolio-ID matching.
    for trade in sell_flows:
        remaining = float(trade["effective_sell_qty"])
        while remaining > 1e-9:
            eligible = [
                lot for lot in lots
                if not lot["delete"]
                and lot["client"] == trade["client"]
                and lot["symbol"] == trade["symbol"]
                and lot["bucket"] == trade["bucket"]
                and lot["qty"] > 1e-9
            ]
            if not eligible:
                stats["sell_ignored_no_buy"] += 1
                stats["sell_excess_ignored"] += 1
                break

            eligible.sort(key=lambda x: (x["buy_price"], str(x.get("buy_date") or ""), str(x.get("id") or "")))
            lot = eligible[0]
            allocated = min(remaining, lot["qty"])
            old_qty = lot["qty"]
            lot["qty"] = old_qty - allocated
            lot["changed"] = True
            stats["sell_allocations"] += 1
            sell_price = float(trade["sell_price"] or 0)
            stats["realised"] += (sell_price - lot["buy_price"]) * allocated

            if lot["qty"] <= 1e-9:
                lot["qty"] = 0.0
                lot["delete"] = True
                stats["fully_closed"] += 1
                if lot["db"]:
                    stats["rows_deleted"] += 1
            else:
                stats["partial_closes"] += 1

            remaining -= allocated

        if remaining > 1e-9:
            stats["sell_excess_ignored"] += 0 if stats["sell_excess_ignored"] else 1

    # Final safety: zero/negative quantities are never active.
    final_lots = [lot for lot in lots if not lot["delete"] and lot["qty"] > 1e-9]
    for lot in final_lots:
        if lot["db"]:
            if lot["ltp"] is None:
                lot["ltp"] = lot["buy_price"]
            lot["market_value"] = lot["qty"] * lot["ltp"]
            lot["pnl"] = (lot["ltp"] - lot["buy_price"]) * lot["qty"]

    return final_lots, lots, stats


def _daily_product_write_supported():
    """Check whether the optional product column exists in Supabase."""
    try:
        supabase.table("holdings").select("product").limit(1).execute()
        return True
    except Exception:
        return False


def _daily_insert_lots(new_lots):
    """Insert newly created lots and preserve Product/Mode when possible."""
    if not new_lots:
        return []
    product_supported = _daily_product_write_supported()
    inserted = []
    product_map = _load_product_map()

    for start in range(0, len(new_lots), 100):
        batch_lots = new_lots[start:start + 100]
        batch = []
        for lot in batch_lots:
            ind_val, cap_val = _classify_symbol_fast(lot["symbol"], allow_remote=True)
            row = {
                "client_id": lot["client"],
                "symbol": lot["symbol"],
                "exchange": "NSE" if _is_fno(lot["symbol"], lot["product"]) else "BSE",
                "quantity": lot["qty"],
                "buy_price": lot["buy_price"],
                "ltp": lot["ltp"],
                "market_value": lot["market_value"],
                "pnl": lot["pnl"],
                "trade_date": _clean_trade_date(lot.get("trade_date")),
                "industry": ind_val,
                "market_cap": cap_val,
            }
            if product_supported:
                row["product"] = lot["product"]
            batch.append(row)

        result = supabase.table("holdings").insert(batch).execute()
        saved = result.data or []
        if len(saved) != len(batch):
            raise RuntimeError(f"Daily BUY insert verification failed: expected {len(batch)}, saved {len(saved)}.")
        inserted.extend(saved)

        for saved_row, lot in zip(saved, batch_lots):
            sid = str(saved_row.get("id") or "").strip()
            pid = str(saved_row.get("portfolio_id") or "").strip()
            if sid:
                product_map[sid] = lot["product"]
            if pid:
                product_map["P:" + pid] = lot["product"]

    _save_product_map(product_map)
    return inserted


def _daily_normalize_existing_products(lots):
    """Normalize active holding Product after a daily update.

    Business rule: ONLY MTF is distinct. Every other broker product label
    (CNC, MARGIN, DELIVERY, INTRADAY, etc.) is stored/displayed as NORMAL.

    Performance fix:
    Update holdings in two batches instead of making one Supabase UPDATE
    request for every holding.
    """
    product_supported = _daily_product_write_supported()
    pm = _load_product_map()

    if not product_supported:
        # Product column is not available; keep the product map updated only.
        for lot in lots:
            if not lot.get("db") or not lot.get("id") or lot.get("delete"):
                continue

            normalized = "MTF" if lot.get("bucket") == "MTF" else "NORMAL"

            sid = str(lot.get("id") or "").strip()
            pid = str(lot.get("portfolio_id") or "").strip()

            if sid:
                pm[sid] = normalized

            if pid:
                pm["P:" + pid] = normalized

        _save_product_map(pm)
        return

    # Collect holding IDs by normalized product.
    mtf_ids = []
    normal_ids = []

    for lot in lots:
        if not lot.get("db") or not lot.get("id") or lot.get("delete"):
            continue

        holding_id = lot.get("id")
        normalized = "MTF" if lot.get("bucket") == "MTF" else "NORMAL"

        if normalized == "MTF":
            mtf_ids.append(holding_id)
        else:
            normal_ids.append(holding_id)

        # Keep the local product map in sync.
        sid = str(holding_id or "").strip()
        pid = str(lot.get("portfolio_id") or "").strip()

        if sid:
            pm[sid] = normalized

        if pid:
            pm["P:" + pid] = normalized

    # Update all MTF holdings in one database request.
    if mtf_ids:
        supabase.table("holdings").update(
            {"product": "MTF"}
        ).in_("id", mtf_ids).execute()

    # Update all NORMAL holdings in one database request.
    if normal_ids:
        supabase.table("holdings").update(
            {"product": "NORMAL"}
        ).in_("id", normal_ids).execute()

    _save_product_map(pm)


def _daily_update_partial_lot(lot):
    """Update only the remaining quantity for a partially sold lot."""
    if not lot["db"] or not lot.get("id"):
        return
    qty = float(lot["qty"])
    ltp = float(lot.get("ltp") or lot["buy_price"])
    data = {
        "quantity": qty,
        # Buy price MUST remain unchanged.
        "buy_price": float(lot["buy_price"]),
        "ltp": ltp,
        "market_value": qty * ltp,
        "pnl": (ltp - float(lot["buy_price"])) * qty,
    }
    supabase.table("holdings").update(data).eq("id", lot["id"]).execute()


def _daily_delete_lots(lots):
    ids = [lot.get("id") for lot in lots if lot.get("db") and lot.get("delete") and lot.get("id") is not None]
    for start in range(0, len(ids), 100):
        batch = ids[start:start + 100]
        if batch:
            supabase.table("holdings").delete().in_("id", batch).execute()

    if ids:
        pm = _load_product_map()
        changed = False
        for sid in ids:
            sid = str(sid)
            if sid in pm:
                pm.pop(sid, None)
                changed = True
        _save_product_map(pm)


def _daily_restore_snapshot(old_rows, old_product_map):
    """Best-effort rollback for Supabase mutations."""
    try:
        current = supabase.table("holdings").select("id").execute().data or []
        ids = [r.get("id") for r in current if r.get("id") is not None]
        for start in range(0, len(ids), 100):
            batch = ids[start:start + 100]
            if batch:
                supabase.table("holdings").delete().in_("id", batch).execute()

        restore = []
        product_supported = _daily_product_write_supported()
        for row in old_rows:
            clean = {k: v for k, v in row.items() if k != "id" and k != "created_at"}
            if not product_supported:
                clean.pop("product", None)
            restore.append(clean)
        for start in range(0, len(restore), 100):
            batch = restore[start:start + 100]
            if batch:
                supabase.table("holdings").insert(batch).execute()
        _save_product_map(old_product_map)
    except Exception as rollback_error:
        print("CRITICAL: daily portfolio rollback failed:", rollback_error)


@app.route("/api/trade-report/upload", methods=["POST"])
def upload_trade_report():
    global last_trade_rows, last_upload_info

    request_id = uuid.uuid4().hex[:12].upper()
    stage = "request received"
    print(f"[TRADE-REPORT {request_id}] upload request received")

    account, auth_error = _require_supervisor(can_manage=True)
    if auth_error:
        # Preserve the existing authorization behavior, but add a request ID
        # when the response is already JSON so the browser can correlate it.
        if isinstance(auth_error, tuple) and len(auth_error) == 2 and hasattr(auth_error[0], "get_json"):
            payload = auth_error[0].get_json(silent=True) or {}
            payload["request_id"] = request_id
            return jsonify(payload), auth_error[1]
        return auth_error
    if not account.get("can_upload"):
        return jsonify({
            "success": False,
            "message": "Daily report upload is restricted to an authorized supervisor.",
            "diagnostic": "The logged-in supervisor does not have daily-report upload permission.",
            "request_id": request_id,
        }), 403

    db_error = _require_db()
    if db_error:
        if isinstance(db_error, tuple) and len(db_error) == 2 and hasattr(db_error[0], "get_json"):
            payload = db_error[0].get_json(silent=True) or {}
            payload["request_id"] = request_id
            return jsonify(payload), db_error[1]
        return db_error

    uploaded = request.files.get("file")
    if uploaded is None or not uploaded.filename:
        return jsonify({
            "success": False,
            "message": "Please choose the daily Excel report.",
            "diagnostic": "No file was received by Flask in multipart field 'file'.",
            "request_id": request_id,
        }), 400

    try:
        stage = "reading Excel workbook"
        sheet_name, raw_rows = _read_trade_excel(uploaded)
        print(f"[TRADE-REPORT {request_id}] Excel read: {uploaded.filename!r}, sheet={sheet_name!r}, rows={len(raw_rows)}")

        stage = "validating trade rows"
        trades = _daily_parse_trades(raw_rows)
        display_rows = _daily_prepare_display(raw_rows)
        print(f"[TRADE-REPORT {request_id}] Parsed trades: {len(trades)}")

        stage = "validating Client IDs"
        # Canonicalize Client IDs case-insensitively BEFORE any database mutation.
        # Only Client IDs present in this uploaded report are needed here.
        report_client_ids = [trade.get("client") for trade in trades]
        print(f"[TRADE-REPORT {request_id}] Loading {len(set(str(x or '').strip() for x in report_client_ids))} report Client IDs")
        client_map = _load_daily_client_map(report_client_ids)
        print(f"[TRADE-REPORT {request_id}] Client ID validation data loaded: {len(client_map)} clients")
        unknown = []
        for trade in trades:
            canonical = client_map.get(trade["client"].lower())
            if not canonical:
                unknown.append(trade["client"])
            else:
                trade["client"] = canonical
        for display in display_rows:
            canonical = client_map.get(str(display["client_id"]).strip().lower())
            if canonical:
                display["client_id"] = canonical

        if unknown:
            unknown = sorted(set(unknown))
            return jsonify({
                "success": False,
                "message": "Unknown Client IDs: " + ", ".join(unknown[:30]),
                "unknown_clients": unknown,
            }), 400

        stage = "reading current holdings"
        # Snapshot current portfolio before computing/applied daily changes.
        old_rows = supabase.table("holdings").select("*").execute().data or []
        print(f"[TRADE-REPORT {request_id}] Current holdings loaded: {len(old_rows)} rows")
        old_product_map = _load_product_map()
        print(f"[TRADE-REPORT {request_id}] Product map loaded: {len(old_product_map)} entries")

        stage = "calculating daily portfolio changes"
        print(f"[TRADE-REPORT {request_id}] Building portfolio result from {len(old_rows)} holdings and {len(trades)} trades")
        final_lots, all_lots, stats = _daily_build_result(
            old_rows, trades, product_map=old_product_map
        )
        print(
            f"[TRADE-REPORT {request_id}] Portfolio calculation complete: "
            f"final={len(final_lots)}, all={len(all_lots)}, "
            f"new={stats['lots_created']}, closed={stats['fully_closed']}, "
            f"partial={stats['partial_closes']}"
        )

        # Any pre-existing active lots that were fully consumed are marked delete.
        delete_lots = [lot for lot in all_lots if lot.get("db") and lot.get("delete")]
        partial_lots = [
            lot for lot in all_lots
            if lot.get("db") and lot.get("changed") and not lot.get("delete")
        ]
        new_lots = [
            lot for lot in final_lots if not lot.get("db")
        ]

        # Track newly generated rows so a later exception can be rolled back.
        inserted_new = []
        try:
            # Update partial existing BUY lots first, delete fully consumed lots,
            # and insert new BUY lots. The in-memory result was calculated using
            # BUY-before-SELL, so the order here does not alter the final state.
            stage = "updating partially sold holdings"
            for lot in partial_lots:
                _daily_update_partial_lot(lot)

            stage = "deleting fully closed holdings"
            _daily_delete_lots(delete_lots)

            stage = "normalizing existing Product values"
            # Normalize Product in every remaining active lot: ONLY MTF is separate;
            # all other broker product labels become NORMAL in the portfolio.
            _daily_normalize_existing_products(final_lots)

            stage = "inserting new BUY lots"
            # Insert only new lots that still have a positive balance after SELL.
            inserted_new = _daily_insert_lots(new_lots)

            stage = "verifying final holdings"
            # Final safety verification: active holdings must never be negative.
            final_db = supabase.table("holdings").select("id,quantity,buy_price,client_id,symbol").execute().data or []
            negative = [r for r in final_db if _clean_number(r.get("quantity")) < -1e-9]
            if negative:
                raise RuntimeError("Negative holding detected after daily update.")

            last_trade_rows = display_rows[:1000]
            last_upload_info = {
                "file_name": uploaded.filename,
                "sheet_name": sheet_name,
                "records_read": len(raw_rows),
                "holdings_inserted": len(inserted_new),
                "old_holdings_removed": len(delete_lots),
                "status": "Processed - legacy V3 daily trade logic applied",
                "upload_date": datetime.now().strftime("%d-%m-%Y %H:%M:%S"),
                "logic": "BUY first; same-price buys aggregated; different prices separate; SELL lowest BUY price first; excess SELL ignored; no negative holdings",
                "summary": stats,
            }
            return jsonify({
                "success": True,
                "message": (
                    f"Daily trade update completed using legacy V3 logic. "
                    f"BUY lots created: {stats['lots_created']}; "
                    f"full lots closed: {stats['fully_closed']}; "
                    f"partial lots changed: {stats['partial_closes']}; "
                    f"excess SELL ignored: {stats['sell_excess_ignored']}."
                ),
                "records_read": len(raw_rows),
                "new_lots_created": stats["lots_created"],
                "full_lots_closed": stats["fully_closed"],
                "partial_lots_changed": stats["partial_closes"],
                "excess_sell_ignored": stats["sell_excess_ignored"],
                "sell_no_buy_ignored": stats["sell_ignored_no_buy"],
                "redirect": url_for("trade_report"),
                "request_id": request_id,
            })

        except Exception as mutation_error:
            print(f"[TRADE-REPORT {request_id}] Mutation failure during {stage}: {mutation_error}")
            traceback.print_exc()
            # The daily update should behave like the legacy updater's
            # work-in-memory-then-save behavior: restore the exact old snapshot
            # if the Supabase mutation fails.
            _daily_restore_snapshot(old_rows, old_product_map)
            raise mutation_error

    except Exception as exc:
        # Keep the detailed diagnostic in the JSON response so the browser
        # shows the real failure instead of a generic JSON parsing error.
        print(f"[TRADE-REPORT {request_id}] FAILED during {stage}: {exc}")
        traceback.print_exc()
        return jsonify({
            "success": False,
            "message": "Trade report processing failed.",
            "error": str(exc),
            "diagnostic": f"Failure occurred while {stage}. Check the server log for request ID {request_id}.",
            "stage": stage,
            "request_id": request_id,
        }), 500


@app.errorhandler(Exception)
def handle_unexpected_exception(exc):
    """Return JSON for unexpected API failures instead of an empty/HTML response."""
    if request.path.startswith("/api/"):
        request_id = uuid.uuid4().hex[:12].upper()
        print(f"[API {request_id}] UNHANDLED EXCEPTION at {request.path}: {exc}")
        traceback.print_exc()
        return jsonify({
            "success": False,
            "message": "The server encountered an unexpected error.",
            "error": str(exc),
            "diagnostic": f"Unhandled server exception while processing {request.path}. Check the server log for request ID {request_id}.",
            "request_id": request_id,
        }), 500
    raise exc


# -------------------------
# Downloads
# -------------------------

def _csv_response(rows, columns, filename):
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(columns)
    for row in rows:
        writer.writerow([row.get(c, "") for c in columns])
    return Response(output.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": f'attachment; filename="{filename}"'})


@app.route("/download/holdings.csv")
def download_holdings():
    account, auth_error = _require_supervisor()
    if auth_error:
        return auth_error
    db_error = _require_db()
    if db_error:
        return db_error
    try:
        rows = _filter_supervisor_holdings(session.get("supervisor_id"), _load_all_holdings())
        export = [{"Client ID": r["client_id"], "Symbol": r["symbol"], "Product": r["product"],
                   "Exchange": r["exchange"], "Trade Date": r.get("trade_date") or "",
                   "MTM": r["mtm"], "LTP": r["ltp"], "Qty": r["qty"], "Buy Price": r["buy_price"],
                   "Change": r["ltp"] - r["buy_price"], "Portfolio ID": r.get("id") or r.get("portfolio_id") or ""}
                  for r in rows]
        default_cols = ["Client ID", "Symbol", "Product", "Exchange", "Trade Date", "MTM", "LTP", "Qty", "Buy Price", "Change", "Portfolio ID"]
        return _csv_response(export, list(export[0].keys()) if export else default_cols, "lms_portfolio.csv")
    except Exception as exc:
        return jsonify({"success": False, "error": str(exc)}), 500


@app.route("/download/client-portfolio.csv")
def download_client_portfolio():
    db_error = _require_db()
    if db_error:
        return db_error
    cid = session.get("client_id")
    if not cid:
        return redirect(url_for("login"))
    try:
        result = supabase.table("holdings").select("*").ilike("client_id", cid).execute()
        rows = []
        for h in result.data or []:
            qty = _clean_number(h.get("quantity")); buy = _clean_number(h.get("buy_price")); ltp = _clean_number(h.get("ltp"), buy)
            rows.append({"Client ID": h.get("client_id"), "Symbol": h.get("symbol"), "Product": _product_for_holding(h),
                         "Exchange": h.get("exchange"), "Trade Date": h.get("trade_date") or "",
                         "MTM": (ltp-buy)*qty, "LTP": ltp, "Qty": qty, "Buy Price": buy, "Change": ltp-buy,
                         "Portfolio ID": h.get("id") or h.get("portfolio_id") or ""})
        rows.sort(key=lambda x: x["MTM"], reverse=True)
        cols = ["Client ID", "Symbol", "Product", "Exchange", "Trade Date", "MTM", "LTP", "Qty", "Buy Price", "Change", "Portfolio ID"]
        return _csv_response(rows, cols, f"portfolio_{cid}.csv")
    except Exception as exc:
        return jsonify({"success": False, "error": str(exc)}), 500


@app.route("/download/clients.csv")
def download_clients():
    account, auth_error = _require_supervisor()
    if auth_error:
        return auth_error
    db_error = _require_db()
    if db_error:
        return db_error
    try:
        clients = _filter_supervisor_clients(session.get("supervisor_id"), _load_all_clients())
        rows = [{"Client ID": c.get("client_id"), "Mobile": c.get("mobile"), "Email": c.get("email"),
                 "DOB": c.get("dob"), "Status": c.get("status")} for c in clients]
        return _csv_response(rows, ["Client ID", "Mobile", "Email", "DOB", "Status"], "lms_clients.csv")
    except Exception as exc:
        return jsonify({"success": False, "error": str(exc)}), 500


# -------------------------
# Permanent Supabase trade history
# -------------------------
def _trade_log_product(row, fallback="-"):
    row = row or {}
    # The product map is the authoritative source for legacy holdings where
    # Product is stored separately from the Supabase holdings columns.
    product_map = _load_product_map()
    keys = [str(row.get("id") or "").strip(), str(row.get("portfolio_id") or "").strip()]
    for key in keys:
        if key:
            mapped = str(product_map.get(key) or product_map.get("P:" + key) or "").strip().upper()
            if mapped and mapped != "-":
                return mapped
    product = str(row.get("product") or fallback or "-").strip().upper()
    return product or "-"


def _append_trade_log(side, row, *, old_values=None, new_values=None, product=None):
    """Write one immutable BUY/SELL/MODIFY event to Supabase trade_logs."""
    row = row or {}
    trade_date = _clean_trade_date(row.get("trade_date") or row.get("date"))
    if not trade_date:
        trade_date = datetime.utcnow().date().isoformat()
    resolved_product = _trade_log_product(row, product)
    old_payload = dict(old_values) if isinstance(old_values, dict) else old_values
    new_payload = dict(new_values if new_values is not None else row) if isinstance(new_values if new_values is not None else row, dict) else new_values
    if isinstance(old_payload, dict):
        old_payload.setdefault("product", resolved_product)
    if isinstance(new_payload, dict):
        new_payload.setdefault("product", resolved_product)
    log_row = {
        "trade_key": str(uuid.uuid4()),
        "trade_date": trade_date,
        "client_id": str(row.get("client_id") or "").strip(),
        "symbol": str(row.get("symbol") or "").strip().upper(),
        "product": resolved_product,
        "side": str(side or "").strip().upper(),
        "exchange": str(row.get("exchange") or "BSE").strip().upper(),
        "quantity": _clean_number(row.get("quantity", row.get("qty", 0))),
        "price": _clean_number(row.get("buy_price", row.get("price", 0))),
        "portfolio_id": str(row.get("portfolio_id") or row.get("id") or "").strip() or None,
        "old_values": json.loads(json.dumps(old_payload, default=str)) if old_payload is not None else None,
        "new_values": json.loads(json.dumps(new_payload, default=str)),
    }
    if not log_row["client_id"] or not log_row["symbol"]:
        raise ValueError("Trade log requires client_id and symbol.")
    result = supabase.table("trade_logs").insert(log_row).execute()
    if not result.data:
        raise RuntimeError("Supabase did not confirm that the trade log was saved.")
    return result.data[0]


def _holding_key_candidates(key):
    raw = str(key or "").strip()
    if not raw:
        return []
    candidates = [raw]
    if raw.isdigit():
        candidates.insert(0, int(raw))
    return candidates


def _holding_snapshot(key):
    for candidate in _holding_key_candidates(key):
        for col in ("id", "portfolio_id"):
            try:
                result = supabase.table("holdings").select("*").eq(col, candidate).limit(1).execute()
                if result.data:
                    return result.data[0]
            except Exception:
                pass
    return None


@app.route("/api/admin/trade-logs", methods=["GET"])
def admin_trade_logs():
    account, auth_error = _require_supervisor()
    if auth_error:
        return auth_error
    db_error = _require_db()
    if db_error:
        return db_error
    try:
        result = supabase.table("trade_logs").select("*").order("created_at", desc=True).limit(5000).execute()
        supervisor_id = session.get("supervisor_id")
        logs = [x for x in (result.data or []) if _supervisor_can_view(supervisor_id, x.get("client_id"))]
        return jsonify({"success": True, "logs": logs, "count": len(logs)})
    except Exception as exc:
        return jsonify({"success": False, "message": "Could not load trade history.", "error": str(exc)}), 500


# -------------------------
# Holdings add / modify / delete
# -------------------------

def _canonical_client(client_id):
    result = supabase.table("clients").select("client_id").ilike("client_id", str(client_id).strip()).limit(1).execute()
    return result.data[0]["client_id"] if result.data else None


def _holding_client_for_key(key):
    for candidate in _holding_key_candidates(key):
        for col in ("id", "portfolio_id"):
            try:
                q = supabase.table("holdings").select("client_id").eq(col, candidate).limit(1).execute()
                if q.data:
                    return q.data[0].get("client_id")
            except Exception:
                pass
    return None


def _holding_update(key, payload):
    sym_up = str(payload.get("symbol") or "").strip().upper()
    ind_val, cap_val = _classify_symbol_fast(sym_up, allow_remote=True)
    data = {"symbol": sym_up,
            "exchange": str(payload.get("exchange") or "BSE").strip().upper(),
            "quantity": _clean_number(payload.get("quantity")),
            "buy_price": _clean_number(payload.get("buy_price")),
            "industry": ind_val,
            "market_cap": cap_val}
    if payload.get("trade_date") not in (None, ""):
        clean_date = _clean_trade_date(payload.get("trade_date"))
        if not clean_date:
            raise ValueError("Invalid trade date.")
        data["trade_date"] = clean_date
    # Preserve existing LTP on modify; market data remains read-only.
    current = None
    for candidate in _holding_key_candidates(key):
        for col in ("id", "portfolio_id"):
            try:
                q = supabase.table("holdings").select("ltp,client_id").eq(col, candidate).limit(1).execute()
                if q.data:
                    current = q.data[0]; break
            except Exception:
                pass
        if current:
            break
    if current:
        data["client_id"] = current.get("client_id")
        data["ltp"] = _clean_number(current.get("ltp"), data["buy_price"])
    else:
        data["client_id"] = _canonical_client(payload.get("client_id"))
        data["ltp"] = data["buy_price"]
    data["market_value"] = data["quantity"] * data["ltp"]
    data["pnl"] = (data["ltp"] - data["buy_price"]) * data["quantity"]
    last_error = None
    for candidate in _holding_key_candidates(key):
        for col in ("id", "portfolio_id"):
            try:
                result = supabase.table("holdings").update(data).eq(col, candidate).execute()
                if result.data:
                    if "product" in payload:
                        product = str(payload.get("product") or "").strip().upper() or "-"
                        pm = _load_product_map()
                        # Persist the product against every identifier used by the
                        # portfolio UI/API. Older rows may be opened by portfolio_id
                        # while the database update resolves them by the Supabase id.
                        sid = str(result.data[0].get("id") or "").strip()
                        pid = str(result.data[0].get("portfolio_id") or "").strip()
                        requested_key = str(key or "").strip()
                        candidate_key = str(candidate or "").strip()
                        for map_key in (sid, requested_key, candidate_key):
                            if map_key:
                                pm[map_key] = product
                        if pid:
                            pm[pid] = product
                            pm["P:" + pid] = product
                        _save_product_map(pm)
                    return result.data
            except Exception as exc:
                last_error = exc
    if last_error:
        raise last_error
    return []


@app.route("/api/holdings/add", methods=["POST"])
def add_holding():
    data = request.get_json(silent=True) or {}
    requested_client = data.get("client_id")
    actor_type, account, auth_error = _require_owner_or_supervisor(requested_client, can_manage=True)
    if auth_error:
        return auth_error
    db_error = _require_db()
    if db_error: return db_error
    client_id = _canonical_client(data.get("client_id"))
    if not client_id:
        return jsonify({"success": False, "message": "Client ID not found."}), 400
    if actor_type == "supervisor" and not _supervisor_can_view(session.get("supervisor_id"), client_id):
        return jsonify({"success": False, "message": "Client is outside this supervisor's access scope."}), 403
    if actor_type == "client" and str(client_id).lower() != str(session.get("client_id") or "").lower():
        return jsonify({"success": False, "message": "You can only add positions to your own portfolio."}), 403
    symbol = str(data.get("symbol") or "").strip().upper()
    qty = _clean_number(data.get("quantity")); buy = _clean_number(data.get("buy_price"))
    exchange = str(data.get("exchange") or "BSE").strip().upper()
    product = str(data.get("product") or exchange).strip().upper()
    if not client_id or not symbol or qty == 0 or buy == 0:
        return jsonify({"success": False, "message": "Valid Client ID, Symbol, Qty and Buy Price are required."}), 400
    try:
        ind_val, cap_val = _classify_symbol_fast(symbol, allow_remote=True)
        row = {"client_id": client_id, "symbol": symbol, "exchange": exchange, "quantity": qty,
               "buy_price": buy, "ltp": buy, "market_value": qty * buy, "pnl": 0,
               "industry": ind_val, "market_cap": cap_val}
        if data.get("trade_date") not in (None, ""):
            clean_date = _clean_trade_date(data.get("trade_date"))
            if not clean_date:
                return jsonify({"success": False, "message": "Invalid trade date."}), 400
            row["trade_date"] = clean_date
        result = supabase.table("holdings").insert(row).execute()
        saved_rows = result.data or []
        if saved_rows:
            saved = saved_rows[0]
            product_map = _load_product_map()
            sid = str(saved.get("id") or "").strip()
            pid = str(saved.get("portfolio_id") or "").strip()
            if sid:
                product_map[sid] = product
            if pid:
                product_map["P:" + pid] = product
            _save_product_map(product_map)
            try:
                _append_trade_log("BUY", saved, product=product, new_values=saved)
            except Exception as log_exc:
                print(f"[TRADE-LOG WARN] BUY audit insert failed: {log_exc}")
        return jsonify({"success": True, "data": saved_rows})
    except Exception as exc:
        return jsonify({"success": False, "message": "Add failed.", "error": str(exc)}), 500


@app.route("/api/holdings/modify", methods=["POST"])
def modify_holding():
    data = request.get_json(silent=True) or {}
    key = data.get("id") or data.get("portfolio_id")
    if key in (None, ""):
        return jsonify({"success": False, "message": "Portfolio ID is required."}), 400
    target_client = _holding_client_for_key(key)
    actor_type, account, auth_error = _require_owner_or_supervisor(target_client, can_manage=True)
    if auth_error:
        return auth_error
    if actor_type == "supervisor" and not _supervisor_can_view(session.get("supervisor_id"), target_client):
        return jsonify({"success": False, "message": "Portfolio record is outside this supervisor's access scope."}), 403
    try:
        old_row = _holding_snapshot(key)
        if not old_row:
            return jsonify({"success": False, "message": "Portfolio record not found."}), 404
        old_product = _trade_log_product(old_row)
        old_snapshot = dict(old_row)
        old_snapshot["product"] = old_product
        updated = _holding_update(key, data)
        if not updated:
            return jsonify({"success": False, "message": "Portfolio record not found."}), 404
        new_row = dict(updated[0])
        new_row["product"] = str(data.get("product") or old_product or "-").strip().upper()
        try:
            _append_trade_log("MODIFY", new_row, product=new_row["product"], old_values=old_snapshot, new_values=new_row)
        except Exception as log_exc:
            print(f"[TRADE-LOG WARN] MODIFY audit insert failed: {log_exc}")
        return jsonify({"success": True, "data": updated})
    except Exception as exc:
        return jsonify({"success": False, "message": "Modify failed.", "error": str(exc)}), 500


@app.route("/api/holdings/delete", methods=["POST"])
def delete_holding():
    data = request.get_json(silent=True) or {}
    key = data.get("id") or data.get("portfolio_id")
    if key in (None, ""):
        return jsonify({"success": False, "message": "Portfolio ID is required."}), 400
    target_client = _holding_client_for_key(key)
    actor_type, account, auth_error = _require_owner_or_supervisor(target_client, can_manage=True)
    if auth_error:
        return auth_error
    if actor_type == "supervisor" and not _supervisor_can_view(session.get("supervisor_id"), target_client):
        return jsonify({"success": False, "message": "Portfolio record is outside this supervisor's access scope."}), 403
    try:
        old_row = _holding_snapshot(key)
        if not old_row:
            return jsonify({"success": False, "message": "Portfolio record not found."}), 404
        deleted = supabase.table("holdings").delete().eq("id", old_row.get("id")).execute()
        if not deleted.data:
            return jsonify({"success": False, "message": "Portfolio record could not be deleted."}), 500
        try:
            _append_trade_log("SELL", old_row, new_values=old_row)
        except Exception as log_exc:
            print(f"[TRADE-LOG WARN] SELL audit insert failed: {log_exc}")
        return jsonify({"success": True, "data": deleted.data})
    except Exception as exc:
        return jsonify({"success": False, "message": "Sell/delete failed.", "error": str(exc)}), 500


@app.route("/api/holdings/hide-selected", methods=["POST"])
def hide_selected_holdings():
    """Persist Admin Hide Selected / Hide Remove state in public.holdings.hide."""
    if supabase is None:
        return jsonify({"success": False, "message": supabase_config_error}), 500

    data = request.get_json(silent=True) or {}
    ids = data.get("ids") or []
    hidden = bool(data.get("hidden", True))
    if not isinstance(ids, list) or not ids:
        return jsonify({"success": False, "message": "Select at least one portfolio row."}), 400

    clean_ids = list(dict.fromkeys(str(value or "").strip() for value in ids if str(value or "").strip()))
    if not clean_ids:
        return jsonify({"success": False, "message": "No valid portfolio IDs were selected."}), 400

    supervisor_id = session.get("supervisor_id")
    session_client = str(session.get("client_id") or "").strip()
    if supervisor_id:
        actor_type = "supervisor"
        account, auth_error = _require_supervisor(can_manage=True)
        if auth_error:
            return auth_error
    elif session_client:
        actor_type = "client"
    else:
        return jsonify({"success": False, "message": "Login required."}), 401

    hide_value = "HIDDEN" if hidden else None
    updated_ids, failed = [], []
    matched_rows = []
    int_ids, str_ids = [], []

    try:
        for key in clean_ids:
            if key.isdigit():
                int_ids.append(int(key))
            else:
                str_ids.append(key)

        fetched = []
        if int_ids:
            r_int = supabase.table("holdings").select("id,portfolio_id,client_id").in_("id", int_ids).execute()
            fetched.extend(r_int.data or [])
        if str_ids:
            try:
                r_str = supabase.table("holdings").select("id,portfolio_id,client_id").in_("id", str_ids).execute()
                fetched.extend(r_str.data or [])
            except Exception:
                pass
            try:
                r_pid = supabase.table("holdings").select("id,portfolio_id,client_id").in_("portfolio_id", str_ids).execute()
                fetched.extend(r_pid.data or [])
            except Exception:
                pass

        by_key = {}
        for r in fetched:
            rid = str(r.get("id") or "").strip()
            pid = str(r.get("portfolio_id") or "").strip()
            if rid:
                by_key[rid] = r
            if pid:
                by_key[pid] = r

        for key in clean_ids:
            row = by_key.get(key)
            if not row:
                failed.append({"id": key, "error": "Portfolio record not found."})
                continue
            cid = str(row.get("client_id") or "").strip()
            if actor_type == "client" and cid.lower() != session_client.lower():
                return jsonify({"success": False, "message": "You can only manage your own portfolio."}), 403
            if actor_type == "supervisor" and not _supervisor_can_view(supervisor_id, cid):
                return jsonify({"success": False, "message": f"Portfolio record {key} is outside this supervisor's access scope."}), 403
            matched_rows.append((key, row))

        if matched_rows:
            target_db_ids = list(dict.fromkeys(r.get("id") for _, r in matched_rows if r.get("id") is not None))
            if target_db_ids:
                upd_res = supabase.table("holdings").update({"hide": hide_value}).in_("id", target_db_ids).execute()
                if upd_res.data is not None and len(upd_res.data) == 0:
                    raise RuntimeError("Supabase did not update any holdings rows. Check the 'hide' column and RLS policies on public.holdings.")
            updated_ids = [k for k, _ in matched_rows]

        if failed and not updated_ids:
            return jsonify({
                "success": False,
                "message": f"Updated 0 of {len(clean_ids)} selected row(s).",
                "updated": updated_ids,
                "failed": failed,
            }), 404

        return jsonify({
            "success": True,
            "message": f"{len(updated_ids)} portfolio row(s) {'hidden' if hidden else 'made visible'} successfully.",
            "updated": updated_ids,
            "failed": failed,
            "hidden": hidden,
        })
    except Exception as exc:
        traceback.print_exc()
        return jsonify({
            "success": False,
            "message": "Could not save Hide status to Supabase.",
            "error": str(exc),
            "updated": updated_ids,
            "failed": failed,
        }), 500


@app.route("/api/holdings/delete-selected", methods=["POST"])
def delete_selected_holdings():
    """Fast batched bulk delete for selected portfolio rows."""
    if supabase is None:
        return jsonify({"success": False, "message": supabase_config_error}), 500

    data = request.get_json(silent=True) or {}
    ids = data.get("ids") or []

    if not isinstance(ids, list) or not ids:
        return jsonify({
            "success": False,
            "message": "Select at least one portfolio row."
        }), 400

    clean_ids = list(dict.fromkeys(str(v or "").strip() for v in ids if str(v or "").strip()))
    if not clean_ids:
        return jsonify({
            "success": False,
            "message": "No valid portfolio IDs were selected."
        }), 400

    supervisor_id = session.get("supervisor_id")
    session_client = str(session.get("client_id") or "").strip()
    if supervisor_id:
        actor_type = "supervisor"
        account, auth_error = _require_supervisor(can_manage=True)
        if auth_error:
            return auth_error
    elif session_client:
        actor_type = "client"
    else:
        return jsonify({"success": False, "message": "Login required."}), 401

    try:
        int_ids = [int(k) for k in clean_ids if k.isdigit()]
        str_ids = [k for k in clean_ids if not k.isdigit()]

        fetched = []
        if int_ids:
            r_int = supabase.table("holdings").select("*").in_("id", int_ids).execute()
            fetched.extend(r_int.data or [])
        if str_ids:
            r_str = supabase.table("holdings").select("*").in_("id", str_ids).execute()
            fetched.extend(r_str.data or [])

        by_key = {}
        for r in fetched:
            rid = str(r.get("id") or "").strip()
            pid = str(r.get("portfolio_id") or "").strip()
            if rid:
                by_key[rid] = r
            if pid:
                by_key[pid] = r

        matched_rows = []
        for key in clean_ids:
            row = by_key.get(key)
            if not row:
                row = _holding_snapshot(key)
            if not row:
                continue
            target_client = str(row.get("client_id") or "").strip()
            if actor_type == "client" and target_client.lower() != session_client.lower():
                return jsonify({"success": False, "message": "You can only manage your own portfolio."}), 403
            if actor_type == "supervisor" and not _supervisor_can_view(supervisor_id, target_client):
                return jsonify({"success": False, "message": "One or more selected records are outside this supervisor's access scope."}), 403
            matched_rows.append(row)

        if not matched_rows:
            return jsonify({"success": False, "message": "Matching portfolio records were not found."}), 404

        db_ids = list(dict.fromkeys(r.get("id") for r in matched_rows if r.get("id") is not None))
        deleted = 0
        for start in range(0, len(db_ids), 200):
            batch = db_ids[start:start + 200]
            if batch:
                res = supabase.table("holdings").delete().in_("id", batch).execute()
                deleted += len(res.data) if isinstance(res.data, list) and res.data else len(batch)

        for row in matched_rows:
            try:
                _append_trade_log("SELL", row, new_values=row)
            except Exception as log_exc:
                print(f"[TRADE-LOG WARN] Bulk SELL audit insert failed: {log_exc}")

        return jsonify({
            "success": True,
            "message": f"Deleted {deleted} selected portfolio record(s).",
            "deleted": deleted
        })

    except Exception as exc:
        return jsonify({
            "success": False,
            "message": "Bulk delete failed.",
            "error": str(exc)
        }), 500
# API error handlers: never send an HTML error page to fetch().json().
@app.errorhandler(404)
def api_404(error):
    if request.path.startswith("/api/"):
        return jsonify({"success": False, "message": "API endpoint not found.", "error": str(error)}), 404
    return error


@app.errorhandler(405)
def api_405(error):
    if request.path.startswith("/api/"):
        return jsonify({"success": False, "message": "HTTP method not allowed.", "error": str(error)}), 405
    return error


@app.errorhandler(500)
def api_500(error):
    if request.path.startswith("/api/"):
        return jsonify({"success": False, "message": "Internal server error.", "error": str(error)}), 500
    return error


@app.route("/api/clients/login-control", methods=["POST"])
def client_login_control():
    """Admin/supervisor-only login access control.

    Changes ONLY clients.status. Supports one client, multi-client selection,
    and Select All. Holdings, LTP, MTM, Excel sync and daily-trade logic are
    not touched.
    """
    account, auth_error = _require_supervisor(can_manage=True)
    if auth_error:
        return auth_error
    db_error = _require_db()
    if db_error:
        return db_error

    data = request.get_json(silent=True) or {}
    ids = data.get("client_ids") or []
    action = str(data.get("action") or "").strip().lower()

    if not isinstance(ids, list) or not ids:
        return jsonify({"success": False, "message": "Select at least one client."}), 400
    if action not in ("activate", "block"):
        return jsonify({"success": False, "message": "Invalid login control action."}), 400

    try:
        all_clients = _load_all_clients()
        cmap = {
            str(c.get("client_id") or "").strip().lower(): c.get("client_id")
            for c in all_clients
            if str(c.get("client_id") or "").strip()
        }

        # Clean and de-duplicate the selection. This is important for
        # multi-select and Select All requests.
        canonical_ids = []
        seen = set()
        missing = []
        denied = []

        for cid in ids:
            key = str(cid or "").strip().lower()
            if not key or key in seen:
                continue
            seen.add(key)
            canonical = cmap.get(key)
            if not canonical:
                missing.append(str(cid))
                continue
            if not _supervisor_can_view(session.get("supervisor_id"), canonical):
                denied.append(canonical)
                continue
            canonical_ids.append(canonical)

        if not canonical_ids:
            return jsonify({
                "success": False,
                "message": "No selected clients are available for this action.",
                "changed": 0,
                "blocked_count": sum(
                    1 for c in all_clients
                    if str(c.get("status") or "").strip().lower() == "blocked"
                    and _supervisor_can_view(session.get("supervisor_id"), c.get("client_id"))
                ),
                "denied": denied,
                "missing": missing
            }), 403 if denied else 400

        new_status = "active" if action == "activate" else "blocked"

        # Use ONE database update for the whole selection instead of one
        # request per client. This makes multi-client and Select All reliable
        # and avoids partial UI/API behaviour from repeated requests.
        result = (
            supabase.table("clients")
            .update({"status": new_status})
            .in_("client_id", canonical_ids)
            .execute()
        )

        # Supabase normally returns updated rows. If it does not, count the
        # operation from the selected IDs so the UI still gets a useful result.
        changed = len(result.data) if isinstance(result.data, list) else len(canonical_ids)

        # Refresh the visible count after the update.
        refreshed = _load_all_clients()
        visible = [
            c for c in refreshed
            if _supervisor_can_view(session.get("supervisor_id"), c.get("client_id"))
        ]
        blocked_count = sum(
            1 for c in visible
            if str(c.get("status") or "").strip().lower() == "blocked"
        )
        active_count = sum(
            1 for c in visible
            if str(c.get("status") or "").strip().lower() in ("", "active")
        )

        response = {
            "success": True,
            "message": f"Login {new_status} for {changed} client(s).",
            "action": action,
            "changed": changed,
            "blocked_count": blocked_count,
            "active_count": active_count,
            "total_count": len(visible),
            "denied": denied,
            "missing": missing,
        }

        if denied or missing:
            response["message"] += " Some selected clients were not changed."

        return jsonify(response)

    except Exception as exc:
        traceback.print_exc()
        return jsonify({
            "success": False,
            "message": "Login access update failed.",
            "error": str(exc)
        }), 500


@app.route("/api/clients/login-control-summary", methods=["GET"])
def client_login_control_summary():
    """Return login status counts for the clients visible to this admin/supervisor.

    The frontend can use this for a dedicated 'Blocked Clients' button/count.
    """
    account, auth_error = _require_supervisor(can_manage=False)
    if auth_error:
        return auth_error
    db_error = _require_db()
    if db_error:
        return db_error

    try:
        all_clients = _load_all_clients()
        visible = [
            c for c in all_clients
            if _supervisor_can_view(session.get("supervisor_id"), c.get("client_id"))
        ]
        blocked = [
            c for c in visible
            if str(c.get("status") or "").strip().lower() == "blocked"
        ]
        active = [
            c for c in visible
            if str(c.get("status") or "").strip().lower() in ("", "active")
        ]

        return jsonify({
            "success": True,
            "blocked_count": len(blocked),
            "active_count": len(active),
            "total_count": len(visible),
            "blocked_client_ids": [c.get("client_id") for c in blocked],
        })
    except Exception as exc:
        traceback.print_exc()
        return jsonify({
            "success": False,
            "message": "Could not load login status summary.",
            "error": str(exc)
        }), 500


@app.route("/api/clients/reset-password", methods=["POST"])
def reset_passwords():
    account, auth_error = _require_supervisor(can_manage=True)
    if auth_error:
        return auth_error
    db_error = _require_db()
    if db_error: return db_error
    data = request.get_json(silent=True) or {}
    ids = data.get("client_ids") or []
    if not isinstance(ids, list) or not ids:
        return jsonify({"success": False, "message": "Select at least one client."}), 400
    try:
        all_clients = _load_all_clients()
        cmap = {str(c.get("client_id") or "").lower(): c.get("client_id") for c in all_clients}
        changed = 0
        for cid in ids:
            canonical = cmap.get(str(cid).strip().lower())
            if canonical and _supervisor_can_view(session.get("supervisor_id"), canonical):
                # Reset password to Client ID, but DO NOT change login status.
                # A blocked account must remain blocked after a password reset.
                supabase.table("clients").update({"password_hash": canonical}).eq("client_id", canonical).execute()
                changed += 1
        return jsonify({"success": True, "message": f"Password reset to Client ID for {changed} client(s)."})
    except Exception as exc:
        return jsonify({"success": False, "message": "Password reset failed.", "error": str(exc)}), 500


@app.route("/api/clients/set-password", methods=["POST"])
def set_passwords():
    """Set a chosen password from Admin without changing account status."""
    account, auth_error = _require_supervisor(can_manage=True)
    if auth_error:
        return auth_error
    db_error = _require_db()
    if db_error:
        return db_error

    data = request.get_json(silent=True) or {}
    ids = data.get("client_ids") or []
    password = str(data.get("password") or "").strip()
    if not isinstance(ids, list) or not ids:
        return jsonify({"success": False, "message": "Select at least one client."}), 400
    if len(password) < 4:
        return jsonify({"success": False, "message": "Password must contain at least 4 characters."}), 400

    try:
        all_clients = _load_all_clients()
        cmap = {str(c.get("client_id") or "").lower(): c.get("client_id") for c in all_clients}
        changed = 0
        for cid in ids:
            canonical = cmap.get(str(cid).strip().lower())
            if canonical and _supervisor_can_view(session.get("supervisor_id"), canonical):
                supabase.table("clients").update({"password_hash": password}).eq("client_id", canonical).execute()
                changed += 1
        return jsonify({"success": True, "message": f"Password updated for {changed} client(s)."})
    except Exception as exc:
        return jsonify({"success": False, "message": "Password update failed.", "error": str(exc)}), 500


@app.route("/change-password", methods=["GET"])
def change_password():
    """Client self-service password change page.

    The page is intentionally generated here so this security feature does not
    require replacing any existing client dashboard HTML template.
    """
    client_id = session.get("client_id")
    if not client_id or session.get("supervisor_id"):
        return redirect(url_for("login"))

    return """<!doctype html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Change Password</title>
<style>
body{font-family:Arial,sans-serif;background:#f4f6f8;margin:0;display:flex;align-items:center;justify-content:center;min-height:100vh}
.box{background:#fff;width:min(420px,92%);padding:28px;border-radius:14px;box-shadow:0 8px 30px rgba(0,0,0,.12)}
h2{margin-top:0}.note{color:#555;font-size:14px;line-height:1.5}.row{margin:14px 0}label{display:block;font-weight:600;margin-bottom:6px}input{width:100%;box-sizing:border-box;padding:11px;border:1px solid #ccc;border-radius:8px;font-size:16px}
button{width:100%;padding:12px;border:0;border-radius:8px;background:#1769aa;color:white;font-size:16px;font-weight:600;cursor:pointer}.msg{margin-top:14px;padding:10px;border-radius:8px;display:none}.ok{background:#e7f7ed;color:#146c35}.err{background:#fdeaea;color:#a11}
</style></head><body><div class="box">
<h2>Change Password</h2>
<p class="note">For your security, please create a new password before entering your portfolio.</p>
<form id="f">
<div class="row"><label>Current Password</label><input id="current_password" type="password" autocomplete="current-password" required></div>
<div class="row"><label>New Password</label><input id="new_password" type="password" autocomplete="new-password" minlength="4" required></div>
<div class="row"><label>Confirm New Password</label><input id="confirm_password" type="password" autocomplete="new-password" minlength="4" required></div>
<button type="submit">Change Password</button><div id="msg" class="msg"></div>
</form></div>
<script>
const f=document.getElementById('f'),msg=document.getElementById('msg');
f.addEventListener('submit',async e=>{e.preventDefault();msg.style.display='none';
const current_password=document.getElementById('current_password').value;
const new_password=document.getElementById('new_password').value;
const confirm_password=document.getElementById('confirm_password').value;
if(new_password!==confirm_password){msg.className='msg err';msg.textContent='New password and confirmation do not match.';msg.style.display='block';return;}
try{const r=await fetch('/api/client/change-password',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({current_password,new_password,confirm_password})});
const text=await r.text();let d;try{d=JSON.parse(text)}catch(_){throw new Error('Server returned an invalid response.');}
if(!r.ok||!d.success){throw new Error(d.message||'Password change failed.');}
msg.className='msg ok';msg.textContent=d.message||'Password changed successfully.';msg.style.display='block';
setTimeout(()=>window.location.href='/client',900);
}catch(err){msg.className='msg err';msg.textContent=err.message;msg.style.display='block';}});
</script></body></html>"""

@app.route("/api/client/change-password", methods=["POST"])
def client_change_password():
    """Allow an authenticated client to change their own password."""
    if not session.get("client_id") or session.get("supervisor_id"):
        return jsonify({"success": False, "message": "Client login required."}), 401
    if supabase is None:
        return jsonify({"success": False, "message": supabase_config_error}), 500

    data = request.get_json(silent=True) or {}
    current_password = str(data.get("current_password") or "").strip()
    new_password = str(data.get("new_password") or "").strip()
    confirm_password = str(data.get("confirm_password") or "").strip()

    if not current_password or not new_password or not confirm_password:
        return jsonify({"success": False, "message": "All password fields are required."}), 400
    if len(new_password) < 4:
        return jsonify({"success": False, "message": "New password must contain at least 4 characters."}), 400
    if new_password != confirm_password:
        return jsonify({"success": False, "message": "New password and confirmation do not match."}), 400

    try:
        client_id = session.get("client_id")
        result = (supabase.table("clients")
                  .select("client_id,password_hash,status")
                  .ilike("client_id", client_id).limit(1).execute())
        if not result.data:
            session.clear()
            return jsonify({"success": False, "message": "Client account not found."}), 404

        client = result.data[0]
        if str(client.get("status") or "").lower() not in ("", "active"):
            session.clear()
            return jsonify({"success": False, "message": "This account is not active."}), 403

        stored = str(client.get("password_hash") or "")
        if stored.lower() != current_password.lower():
            return jsonify({"success": False, "message": "Current password is incorrect."}), 401
        if new_password.lower() == stored.lower():
            return jsonify({"success": False, "message": "New password must be different from the current password."}), 400

        update = (supabase.table("clients")
                  .update({"password_hash": new_password})
                  .eq("client_id", client.get("client_id"))
                  .execute())
        if update.data is None:
            return jsonify({"success": False, "message": "Could not save the new password."}), 500

        session["password_change_required"] = False
        return jsonify({"success": True, "message": "Password changed successfully."})
    except Exception as exc:
        traceback.print_exc()
        return jsonify({"success": False, "message": "Password change failed.", "error": str(exc)}), 500


@app.route("/api/login", methods=["POST"])
def api_login():
    if supabase is None:
        return jsonify({"success": False, "message": supabase_config_error}), 500
    data = request.get_json(silent=True) or {}
    client_id = str(data.get("client_id") or "").strip(); password = str(data.get("password") or "").strip()
    if not client_id or not password:
        return jsonify({"success": False, "message": "Client ID and Password are required."}), 400
    try:
        result = supabase.table("clients").select("client_id,password_hash,status").ilike("client_id", client_id).limit(1).execute()
        if not result.data: return jsonify({"success": False, "message": "Invalid Client ID or Password."}), 401
        client = result.data[0]
        if str(client.get("status") or "").lower() not in ("", "active"):
            return jsonify({"success": False, "message": "This account is not active."}), 403
        if str(client.get("password_hash") or "").lower() != password.lower():
            return jsonify({"success": False, "message": "Invalid Client ID or Password."}), 401
        return jsonify({"success": True, "client_id": client.get("client_id")})
    except Exception as exc:
        return jsonify({"success": False, "message": "Login error", "error": str(exc)}), 500


@app.route("/api/portfolio/<client_id>")
def get_portfolio(client_id):
    if supabase is None: return jsonify({"success": False, "message": supabase_config_error}), 500
    try:
        result = supabase.table("holdings").select("*").ilike("client_id", client_id).execute()
        return jsonify({"success": True, "data": result.data or []})
    except Exception as exc:
        return jsonify({"success": False, "error": str(exc)}), 500





@app.route("/screener-window")
def screener_window_page():
    """Serve the standalone screener UI; selected symbol is passed in the query string."""
    screener_file = Path(__file__).with_name("screener_window.html")
    if not screener_file.is_file():
        return "screener_window.html is missing beside render_server.py", 404
    return send_file(str(screener_file), mimetype="text/html")



@app.route("/api/screener-live/<path:symbol>", methods=["GET"])
def api_screener_live(symbol):
    """Return latest available Yahoo quote plus daily history for Screener UI.

    The UI uses daily candles for RSI/SMA/EMA/52-week calculations. Those
    candles alone can leave LTP stuck on the previous daily close. Fetch a
    short-interval chart as well and merge its latest traded price/volume/time
    into the daily chart metadata. This keeps the existing browser-side
    calculations and all other application logic unchanged.
    """
    raw_symbol = str(symbol or "").strip().upper()
    clean_symbol = re.sub(r"[^A-Z0-9&._-]", "", raw_symbol)
    if not clean_symbol:
        return jsonify({"success": False, "message": "Invalid stock symbol."}), 400

    # Preserve an explicit Yahoo suffix. Otherwise try NSE first, then BSE.
    if clean_symbol.endswith(".NS"):
        base_symbol = clean_symbol[:-3]
        tickers = [clean_symbol, base_symbol + ".BO"]
    elif clean_symbol.endswith(".BO"):
        base_symbol = clean_symbol[:-3]
        tickers = [clean_symbol, base_symbol + ".NS"]
    elif clean_symbol.startswith("^"):
        tickers = [clean_symbol]
    else:
        tickers = [clean_symbol + ".NS", clean_symbol + ".BO"]

    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/131.0.0.0 Safari/537.36"
        ),
        "Accept": "application/json,text/plain,*/*",
        "Accept-Language": "en-US,en;q=0.9",
    }
    last_error = "Yahoo Finance returned no usable quote or price history"

    def fetch_chart(session, host, ticker, period, interval):
        endpoint = f"https://{host}/v8/finance/chart/{quote(ticker, safe='')}"
        response = session.get(
            endpoint,
            params={
                "range": period,
                "interval": interval,
                "events": "div,splits",
                "includePrePost": "false",
            },
            headers=headers,
            timeout=(4, 12),
        )
        response.raise_for_status()
        payload = response.json()
        chart_obj = payload.get("chart") or {}
        if chart_obj.get("error"):
            err = chart_obj.get("error") or {}
            raise RuntimeError(err.get("description") or err.get("code") or "Yahoo chart error")
        results = chart_obj.get("result") or []
        if not results:
            raise RuntimeError("Yahoo returned an empty chart result")
        return results[0] or {}

    for ticker in tickers:
        for host in ("query1.finance.yahoo.com", "query2.finance.yahoo.com"):
            try:
                with requests.Session() as session:
                    # Daily history is retained for the existing technical calculations.
                    daily = fetch_chart(session, host, ticker, "1y", "1d")
                    daily_quote = ((daily.get("indicators") or {}).get("quote") or [{}])[0] or {}
                    daily_closes = [
                        value for value in (daily_quote.get("close") or [])
                        if isinstance(value, (int, float)) and value > 0
                    ]
                    if len(daily_closes) < 30:
                        raise RuntimeError(f"{ticker}: insufficient daily history for technical indicators")

                    daily_meta = dict(daily.get("meta") or {})
                    latest_price = None
                    latest_volume = None
                    latest_timestamp = None
                    quote_interval = None

                    # Prefer the latest 5-minute traded price; try 1-minute data if
                    # the 5-minute endpoint is temporarily empty for this symbol.
                    for period, interval in (("5d", "5m"), ("1d", "1m")):
                        try:
                            intraday = fetch_chart(session, host, ticker, period, interval)
                            intraday_meta = intraday.get("meta") or {}
                            intraday_quote = ((intraday.get("indicators") or {}).get("quote") or [{}])[0] or {}
                            closes = intraday_quote.get("close") or []
                            volumes = intraday_quote.get("volume") or []
                            stamps = intraday.get("timestamp") or []
                            for index in range(min(len(closes), len(stamps)) - 1, -1, -1):
                                value = closes[index]
                                if isinstance(value, (int, float)) and value > 0:
                                    latest_price = float(value)
                                    latest_timestamp = stamps[index]
                                    if index < len(volumes) and isinstance(volumes[index], (int, float)):
                                        latest_volume = int(volumes[index])
                                    quote_interval = interval
                                    break
                            # Yahoo's regularMarketPrice is preferred when it is
                            # newer than the final candle (e.g. current session tick).
                            meta_price = intraday_meta.get("regularMarketPrice")
                            meta_time = intraday_meta.get("regularMarketTime")
                            if isinstance(meta_price, (int, float)) and meta_price > 0:
                                if (latest_timestamp is None or not meta_time or meta_time >= latest_timestamp):
                                    latest_price = float(meta_price)
                                    latest_timestamp = meta_time or latest_timestamp
                                    quote_interval = "Yahoo regular-market quote"
                            if latest_price is not None:
                                # Preserve authoritative exchange metadata from the intraday response.
                                for key in (
                                    "regularMarketTime", "regularMarketVolume", "previousClose",
                                    "chartPreviousClose", "currency", "exchangeName",
                                    "fullExchangeName", "marketState", "instrumentType",
                                    "fiftyTwoWeekHigh", "fiftyTwoWeekLow",
                                ):
                                    if intraday_meta.get(key) is not None:
                                        daily_meta[key] = intraday_meta[key]
                                break
                        except Exception as intraday_exc:
                            last_error = f"{ticker} intraday {interval}: {intraday_exc}"

                    # If intraday data is unavailable (closed market/provider limits),
                    # use Yahoo's latest regular-market quote, then the last daily close.
                    if latest_price is not None:
                        daily_meta["regularMarketPrice"] = latest_price
                    elif isinstance(daily_meta.get("regularMarketPrice"), (int, float)) and daily_meta["regularMarketPrice"] > 0:
                        latest_price = float(daily_meta["regularMarketPrice"])
                    else:
                        latest_price = float(daily_closes[-1])
                        daily_meta["regularMarketPrice"] = latest_price

                    if latest_volume is not None and not daily_meta.get("regularMarketVolume"):
                        daily_meta["regularMarketVolume"] = latest_volume
                    if latest_timestamp and not daily_meta.get("regularMarketTime"):
                        daily_meta["regularMarketTime"] = latest_timestamp
                    daily_meta["lmsQuoteInterval"] = quote_interval or "latest available Yahoo quote/daily close"
                    daily_meta["lmsQuoteSource"] = "Yahoo Finance chart"
                    daily["meta"] = daily_meta

                    response_obj = jsonify({
                        "success": True,
                        "symbol": ticker,
                        "chart": {"result": [daily], "error": None},
                    })
                    response_obj.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
                    response_obj.headers["Pragma"] = "no-cache"
                    response_obj.headers["Expires"] = "0"
                    return response_obj
            except Exception as exc:
                last_error = f"{ticker} via {host}: {exc}"

    return jsonify({
        "success": False,
        "message": "Latest market data is unavailable for this script from Yahoo Finance.",
        "error": str(last_error),
    }), 502


@app.route("/api/screener/<path:symbol>", methods=["GET"])
def api_screener_proxy(symbol):
    """Fetch live Screener.in company fundamentals & URL for desktop split-screen."""
    account, auth_error = _require_supervisor()
    if auth_error:
        return auth_error
    clean_sym = re.sub(r"[^A-Za-z0-9]", "", (symbol or "").upper())
    if not clean_sym:
        return jsonify({"success": False, "message": "Invalid stock symbol."}), 400

    urls = [
        f"https://www.screener.in/company/{clean_sym}/consolidated/",
        f"https://www.screener.in/company/{clean_sym}/",
    ]
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                      "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    }
    html_body = ""
    final_url = urls[0]
    for candidate in urls:
        try:
            resp = requests.get(candidate, headers=headers, timeout=8)
            if resp.status_code == 200 and "<h1" in resp.text:
                html_body = resp.text
                final_url = candidate
                break
        except Exception:
            continue

    title_m = re.search(r"<h1[^>]*>(.*?)</h1>", html_body, re.S | re.I)
    company_name = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", title_m.group(1))).strip() if title_m else clean_sym

    ratios = []
    for li_m in re.finditer(r'<li class="flex flex-space-between"[^>]*>(.*?)</li>', html_body, re.S):
        block = li_m.group(1)
        nm = re.search(r'<span class="name"[^>]*>(.*?)</span>', block, re.S)
        vl = re.search(r'<span class="nowrap value"[^>]*>(.*?)</span>', block, re.S)
        if nm and vl:
            k = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", nm.group(1))).strip()
            v = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", vl.group(1))).strip()
            if k:
                ratios.append({"label": k, "value": v})

    about_m = re.search(r'<div class="sub show-more-box about"[^>]*>(.*?)</div>', html_body, re.S)
    about_txt = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", about_m.group(1))).strip() if about_m else ""

    return jsonify({
        "success": True,
        "symbol": clean_sym,
        "company_name": company_name,
        "url": final_url,
        # Return every company-specific ratio found on the selected Screener page.
        # The browser uses these rows to refresh all categories and the four summary cards.
        "ratios": ratios,
        "about": about_txt[:420],
    })



# ============================================================
# SUPABASE FULL BACKUP & SCHEMA EXPORT (FOR NEW SUPABASE SETUP)
# ============================================================
SUPABASE_BACKUP_TABLES = [
    "admin_otp_codes",
    "admins",
    "aging",
    "aging_90days",
    "brk",
    "client_financial_details",
    "client_financial_details_ordered",
    "clients",
    "holdings",
    "profit_milestone_log",
    "symbol_master",
    "trade_logs",
]

SUPABASE_SCHEMA_SQL = """-- LMS Portfolio Supabase Schema (Run in SQL Editor of a new Supabase project)
CREATE TABLE IF NOT EXISTS public.admins (
    id BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY,
    admin_id TEXT UNIQUE NOT NULL,
    name TEXT,
    password_hash TEXT,
    email TEXT,
    telegram_chat_id TEXT,
    role TEXT DEFAULT 'admin',
    status TEXT DEFAULT 'active',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.admin_otp_codes (
    id BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY,
    admin_id TEXT NOT NULL,
    otp_code TEXT NOT NULL,
    expires_at TIMESTAMPTZ,
    used BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.clients (
    id BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY,
    client_id TEXT UNIQUE NOT NULL,
    client_name TEXT,
    mobile TEXT,
    email TEXT,
    dob TEXT,
    password_hash TEXT,
    status TEXT DEFAULT 'active',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.holdings (
    id BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY,
    portfolio_id TEXT,
    client_id TEXT NOT NULL,
    symbol TEXT NOT NULL,
    exchange TEXT DEFAULT 'BSE',
    product TEXT DEFAULT 'NORMAL',
    quantity NUMERIC DEFAULT 0,
    buy_price NUMERIC DEFAULT 0,
    ltp NUMERIC DEFAULT 0,
    market_value NUMERIC DEFAULT 0,
    pnl NUMERIC DEFAULT 0,
    trade_date DATE,
    industry TEXT DEFAULT 'Unclassified',
    market_cap TEXT DEFAULT 'Unclassified',
    hide TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.trade_logs (
    id BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY,
    trade_key TEXT,
    trade_date DATE,
    client_id TEXT NOT NULL,
    symbol TEXT NOT NULL,
    product TEXT,
    side TEXT,
    exchange TEXT,
    quantity NUMERIC DEFAULT 0,
    price NUMERIC DEFAULT 0,
    portfolio_id TEXT,
    old_values JSONB,
    new_values JSONB,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.client_financial_details (
    id BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY,
    client_id TEXT NOT NULL,
    net_debit NUMERIC DEFAULT 0,
    net_credit NUMERIC DEFAULT 0,
    mtf_debit NUMERIC DEFAULT 0,
    mtf_cash NUMERIC DEFAULT 0,
    pledge_value NUMERIC DEFAULT 0,
    available_cash NUMERIC,
    available_margin NUMERIC,
    record_date DATE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE OR REPLACE VIEW public.client_financial_details_ordered AS
SELECT * FROM public.client_financial_details ORDER BY id DESC;

CREATE TABLE IF NOT EXISTS public.aging (
    id BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY,
    client_id TEXT NOT NULL,
    current_dr_cr NUMERIC DEFAULT 0,
    t_3 NUMERIC DEFAULT 0,
    t_4 NUMERIC DEFAULT 0,
    t_5_br_sqr_off NUMERIC DEFAULT 0,
    t_6_ho_sqr_off NUMERIC DEFAULT 0,
    t_7_ho_sqr_off NUMERIC DEFAULT 0,
    t_8_ho_sqr_off NUMERIC DEFAULT 0,
    as_of_date DATE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.aging_90days (
    id BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY,
    client_code TEXT NOT NULL,
    currbalance NUMERIC DEFAULT 0,
    t_70 NUMERIC DEFAULT 0,
    t_75 NUMERIC DEFAULT 0,
    t_80 NUMERIC DEFAULT 0,
    t_85 NUMERIC DEFAULT 0,
    t_86 NUMERIC DEFAULT 0,
    t_87 NUMERIC DEFAULT 0,
    t_88 NUMERIC DEFAULT 0,
    t_89 NUMERIC DEFAULT 0,
    t_90 NUMERIC DEFAULT 0,
    total_stock_value NUMERIC DEFAULT 0,
    collateral_value NUMERIC DEFAULT 0,
    as_of_date DATE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.brk (
    id BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY,
    client_id TEXT,
    symbol TEXT,
    brokerage NUMERIC DEFAULT 0,
    trade_date DATE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.profit_milestone_log (
    id BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY,
    client_id TEXT,
    symbol TEXT,
    milestone TEXT,
    profit_amount NUMERIC DEFAULT 0,
    notified_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.symbol_master (
    id BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY,
    symbol TEXT UNIQUE NOT NULL,
    company_name TEXT,
    bse_code TEXT,
    nse_symbol TEXT,
    isin TEXT,
    industry TEXT,
    market_cap TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);
"""


def _fetch_full_supabase_table(table_name):
    rows = []
    page_size = 1000
    start = 0
    while True:
        res = (
            supabase.table(table_name)
            .select("*")
            .range(start, start + page_size - 1)
            .execute()
        )
        page = res.data or []
        rows.extend(page)
        if len(page) < page_size:
            break
        start += page_size
    return rows


def _rows_to_csv_bytes(rows):
    buf = io.StringIO()
    if not rows:
        buf.write("")
        return buf.getvalue().encode("utf-8-sig")
    cols = []
    seen = set()
    for r in rows:
        if isinstance(r, dict):
            for k in r.keys():
                if k not in seen:
                    seen.add(k)
                    cols.append(k)
    writer = csv.DictWriter(buf, fieldnames=cols, extrasaction="ignore")
    writer.writeheader()
    for r in rows:
        clean_row = {}
        for k in cols:
            v = r.get(k)
            if isinstance(v, (dict, list)):
                clean_row[k] = json.dumps(v, ensure_ascii=False)
            elif v is None:
                clean_row[k] = ""
            else:
                clean_row[k] = v
        writer.writerow(clean_row)
    return buf.getvalue().encode("utf-8-sig")


@app.route("/api/admin/supabase-backup/status", methods=["GET"])
def admin_supabase_backup_status():
    account, auth_error = _require_supervisor(can_manage=False)
    if auth_error:
        return auth_error
    db_error = _require_db()
    if db_error:
        return db_error
    if not account.get("is_main_admin") and str(session.get("supervisor_id") or "") != MAIN_ADMIN_ID:
        return jsonify({"success": False, "message": "Main Admin access required."}), 403

    tables_info = []
    for tbl in SUPABASE_BACKUP_TABLES:
        try:
            rows = _fetch_full_supabase_table(tbl)
            tables_info.append({
                "table": tbl,
                "count": len(rows),
                "available": True,
                "type": "VIEW" if tbl == "client_financial_details_ordered" else "TABLE",
            })
        except Exception as exc:
            tables_info.append({
                "table": tbl,
                "count": 0,
                "available": False,
                "type": "VIEW" if tbl == "client_financial_details_ordered" else "TABLE",
                "error": str(exc),
            })
    return jsonify({"success": True, "tables": tables_info})


@app.route("/api/admin/supabase-backup/table/<table_name>", methods=["GET"])
def admin_supabase_backup_single(table_name):
    account, auth_error = _require_supervisor(can_manage=False)
    if auth_error:
        return auth_error
    db_error = _require_db()
    if db_error:
        return db_error
    if not account.get("is_main_admin") and str(session.get("supervisor_id") or "") != MAIN_ADMIN_ID:
        return jsonify({"success": False, "message": "Main Admin access required."}), 403

    tbl = str(table_name or "").strip()
    if tbl not in SUPABASE_BACKUP_TABLES:
        return jsonify({"success": False, "message": f"Unsupported table: {tbl}"}), 400

    try:
        rows = _fetch_full_supabase_table(tbl)
        csv_bytes = _rows_to_csv_bytes(rows)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return Response(
            csv_bytes,
            mimetype="text/csv; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="{tbl}_{stamp}.csv"'},
        )
    except Exception as exc:
        return jsonify({"success": False, "message": f"Could not export {tbl}.", "error": str(exc)}), 500


@app.route("/api/admin/supabase-backup/schema.sql", methods=["GET"])
def admin_supabase_backup_schema():
    account, auth_error = _require_supervisor(can_manage=False)
    if auth_error:
        return auth_error
    if not account.get("is_main_admin") and str(session.get("supervisor_id") or "") != MAIN_ADMIN_ID:
        return jsonify({"success": False, "message": "Main Admin access required."}), 403
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return Response(
        SUPABASE_SCHEMA_SQL.encode("utf-8"),
        mimetype="application/sql; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="lms_supabase_schema_{stamp}.sql"'},
    )


@app.route("/api/admin/supabase-backup/download-all", methods=["GET"])
def admin_supabase_backup_download_all():
    account, auth_error = _require_supervisor(can_manage=False)
    if auth_error:
        return auth_error
    db_error = _require_db()
    if db_error:
        return db_error
    if not account.get("is_main_admin") and str(session.get("supervisor_id") or "") != MAIN_ADMIN_ID:
        return jsonify({"success": False, "message": "Main Admin access required."}), 403

    import zipfile as _zipfile
    mem = io.BytesIO()
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    manifest = {
        "exported_at": datetime.now().isoformat(),
        "project": "lms-portfolio",
        "tables": [],
    }
    with _zipfile.ZipFile(mem, "w", _zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("00_CREATE_ALL_TABLES_SCHEMA.sql", SUPABASE_SCHEMA_SQL)
        for tbl in SUPABASE_BACKUP_TABLES:
            try:
                rows = _fetch_full_supabase_table(tbl)
                zf.writestr(f"csv/{tbl}.csv", _rows_to_csv_bytes(rows))
                zf.writestr(f"json/{tbl}.json", json.dumps(rows, indent=2, default=str, ensure_ascii=False))
                manifest["tables"].append({"table": tbl, "rows": len(rows), "status": "ok"})
            except Exception as exc:
                manifest["tables"].append({"table": tbl, "rows": 0, "status": "error", "error": str(exc)})
        zf.writestr("00_BACKUP_MANIFEST.json", json.dumps(manifest, indent=2))
    mem.seek(0)
    return send_file(
        mem,
        mimetype="application/zip",
        as_attachment=True,
        download_name=f"lms_supabase_full_backup_{stamp}.zip",
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")), debug=os.environ.get("FLASK_DEBUG", "").lower() == "true")
