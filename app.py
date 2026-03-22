import os
import json
from datetime import datetime
from flask import Flask, render_template, request, jsonify
import gspread
from oauth2client.service_account import ServiceAccountCredentials

app = Flask(__name__)
META_FILE = 'meta.json'
SPREADSHEET_NAME = 'Data Management System'

COLUMNS = ['Date', 'Category', 'Material', 'Unit', 'Qty', 'Supplier', 'Amount']

# Setup Google Sheets API
scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
creds = ServiceAccountCredentials.from_json_keyfile_name('credentials.json', scope)
client = gspread.authorize(creds)

def load_meta():
    if not os.path.exists(META_FILE):
        default_meta = {"clients": [], "categories": []}
        with open(META_FILE, 'w') as f:
            json.dump(default_meta, f)
        return default_meta
    with open(META_FILE, 'r') as f:
        return json.load(f)

def save_meta(meta):
    with open(META_FILE, 'w') as f:
        json.dump(meta, f)

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/api/meta', methods=['GET'])
def get_meta():
    return jsonify(load_meta())

@app.route('/api/meta', methods=['POST'])
def update_meta():
    data = request.json
    meta = load_meta()
    
    if 'new_client' in data and data['new_client'] not in meta['clients']:
        meta['clients'].append(data['new_client'])
    if 'new_category' in data and data['new_category'] not in meta['categories']:
        meta['categories'].append(data['new_category'])
        
    if 'delete_client' in data and data['delete_client'] in meta['clients']:
        meta['clients'].remove(data['delete_client'])
    if 'delete_category' in data and data['delete_category'] in meta['categories']:
        meta['categories'].remove(data['delete_category'])
        
    save_meta(meta)
    return jsonify({"success": True, "meta": meta})

@app.route('/api/submit', methods=['POST'])
def submit_data():
    try:
        data = request.json
        client_name = data.get('client')
        entry_type = data.get('type', 'material') # 'material' or 'money'
        
        if not client_name:
            return jsonify({"success": False, "error": "Client Name is required"}), 400
            
        # Open Google Sheet
        try:
            sheet = client.open(SPREADSHEET_NAME)
        except gspread.exceptions.SpreadsheetNotFound:
            return jsonify({
                "success": False, 
                "error": f"Could not find a Google Sheet named '{SPREADSHEET_NAME}'. Make sure you created it and shared it with the service account email."
            }), 404
            
        if entry_type == 'material':
            row_data = [
                data.get('date'),
                data.get('category'),
                data.get('material'),
                data.get('unit'),
                data.get('qty'),
                data.get('supplier'),
                data.get('amount')
            ]
            worksheet_name = client_name
            columns = COLUMNS
        else:
            # Money entry
            row_data = [
                data.get('date'),
                data.get('particulars'),
                data.get('amount'),
                data.get('mode')
            ]
            worksheet_name = f"{client_name} - Payments"
            columns = ['Date', 'Particulars', 'Amount Received', 'Mode']

        # Check if worksheet exists, if not create it
        try:
            worksheet = sheet.worksheet(worksheet_name)
        except gspread.exceptions.WorksheetNotFound:
            worksheet = sheet.add_worksheet(title=worksheet_name, rows="100", cols="20")
            worksheet.append_row(columns)
            
        # Append data
        worksheet.append_row(row_data)
        
        return jsonify({"success": True})
        
    except Exception as e:
        print(f"Error saving data: {str(e)}")
        return jsonify({"success": False, "error": str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, port=5000)
