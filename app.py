from flask import Flask, render_template, request, redirect, url_for, flash, send_from_directory, jsonify, abort, make_response
from werkzeug.utils import secure_filename
from pathlib import Path
from datetime import datetime, timezone
import sqlite3, uuid, os, json, csv, io, smtplib
from email.message import EmailMessage
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image as RLImage
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from xml.sax.saxutils import escape
ROOT=Path(__file__).resolve().parent
try:
    from dotenv import load_dotenv
    load_dotenv(ROOT/'.env')
except Exception:
    pass
from app.analyzer import analyze
from app.assessment import assess
UPLOAD=ROOT/'uploads'; REPORTS=ROOT/'reports'; DB=ROOT/'instance'/'roadwatch.sqlite3'
for d in (UPLOAD,REPORTS,DB.parent): d.mkdir(parents=True,exist_ok=True)
ALLOWED={'jpg','jpeg','png','webp','mp4','mov','avi','mkv','webm'}
app=Flask(__name__); app.secret_key=os.getenv('SECRET_KEY') or os.urandom(32)
app.config['MAX_CONTENT_LENGTH']=180*1024*1024


def connect():
    c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; return c

def init_db():
    with connect() as c:
        c.execute('''CREATE TABLE IF NOT EXISTS inspections (
        id TEXT PRIMARY KEY, created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
        road_name TEXT, district TEXT, ward TEXT, road_type TEXT, latitude REAL, longitude REAL,
        reporter TEXT, contact TEXT, media_file TEXT, media_kind TEXT, annotated_files TEXT,
        last_repaired TEXT, traffic_level TEXT, water_exposure TEXT, measured_depth_cm REAL,
        affected_length_m REAL, affected_width_m REAL, notes TEXT, vision_json TEXT,
        assessment_json TEXT, status TEXT DEFAULT 'Submitted', assigned_to TEXT,
        official_notes TEXT, repair_started TEXT, repair_completed TEXT, verified_by TEXT,
        repair_method TEXT, repair_material TEXT
        )''')
        # Lightweight migration for databases created by earlier RoadWatch versions.
        columns={row['name'] for row in c.execute('PRAGMA table_info(inspections)').fetchall()}
        if 'repair_method' not in columns: c.execute('ALTER TABLE inspections ADD COLUMN repair_method TEXT')
        if 'repair_material' not in columns: c.execute('ALTER TABLE inspections ADD COLUMN repair_material TEXT')
        c.execute('CREATE INDEX IF NOT EXISTS idx_inspections_created ON inspections(created_at DESC)')


def repair_life_forecast(record):
    """Transparent prototype heuristic: recommends a re-check window, not a guaranteed failure date."""
    if not record.get('repair_completed'):
        return {'available':False}
    method=(record.get('repair_method') or '').strip()
    traffic=record.get('traffic_level') or 'Unknown'
    water=record.get('water_exposure') or 'Unknown'
    # These are operational follow-up windows for a prototype, not empirically validated pavement-life estimates.
    if method == 'Temporary patch':
        low,high=1,3
    elif method in ('Pothole patch','Partial-depth repair'):
        low,high=3,6
    elif method in ('Surface treatment','Resurfacing'):
        low,high=6,12
    elif method == 'Reconstruction':
        low,high=12,18
    else:
        low,high=3,6
    reasons=[]
    if traffic in ('High','Very high'):
        low=max(1,low//2); high=max(low+1,high//2); reasons.append('high traffic exposure')
    if water in ('Seasonal water','Standing water'):
        low=max(1,low//2); high=max(low+1,high//2); reasons.append('water/drainage exposure')
    if record.get('measured_depth_cm') is not None and float(record['measured_depth_cm']) >= 5:
        low=max(1,low-1); high=max(low+1,high-1); reasons.append('recorded defect depth was at least 5 cm')
    if not method:
        reasons.append('repair method not recorded; default patch window used')
    return {'available':True,'low_months':low,'high_months':high,
            'window':f'{low}–{high} months', 'confidence':'Low — rule-based prototype',
            'basis':'; '.join(reasons) if reasons else 'No shortening factors recorded; default method window used',
            'note':'This is a provisional follow-up / re-repair review window, not a prediction that failure will occur by this date. It is not trained or validated against historical repair outcomes. Re-inspect the site and update the record; do not use it as an engineering guarantee.'}

def row_to_dict(r):
    d=dict(r); d['vision']=json.loads(d.pop('vision_json') or '{}'); d['assessment']=json.loads(d.pop('assessment_json') or '{}'); d['annotated_files']=json.loads(d.get('annotated_files') or '[]'); d['repair_forecast']=repair_life_forecast(d); return d

@app.route('/')
def dashboard():
    with connect() as c:
        rows=c.execute('SELECT * FROM inspections ORDER BY created_at DESC').fetchall()
    data=[row_to_dict(x) for x in rows]
    stats={'total':len(data),'urgent':sum(x['assessment'].get('urgency_rank',5)<=2 for x in data),
           'open':sum(x['status'] not in ('Completed','Closed') for x in data),
           'completed':sum(x['status']=='Completed' for x in data)}
    return render_template('dashboard.html', reports=data, stats=stats)

@app.route('/inspection/new',methods=['GET','POST'])
def new_inspection():
    if request.method=='POST':
        f=request.files.get('media')
        if not f or not f.filename: flash('Choose an image or video first.','error'); return redirect(url_for('new_inspection'))
        ext=f.filename.rsplit('.',1)[-1].lower() if '.' in f.filename else ''
        if ext not in ALLOWED: flash('Unsupported file format.','error'); return redirect(url_for('new_inspection'))
        rid=uuid.uuid4().hex[:10].upper(); safe=secure_filename(f.filename); filename=f'{rid}_{safe}'
        source=UPLOAD/filename; f.save(source)
        try:
            vision=analyze(source,UPLOAD/f'{rid}_analysis',float(request.form.get('confidence',.25)))
        except Exception as e:
            source.unlink(missing_ok=True); flash(f'Analysis failed: {e}','error'); return redirect(url_for('new_inspection'))
        form=request.form.to_dict(); assessment=assess(vision,form)
        def num(key):
            try: return float(form[key]) if form.get(key) else None
            except (ValueError,TypeError): return None
        lat,lon=num('latitude'),num('longitude')
        if lat is not None and not -90<=lat<=90: lat=None
        if lon is not None and not -180<=lon<=180: lon=None
        now=datetime.now(timezone.utc).isoformat(timespec='seconds')
        ann=[f'{rid}_analysis/{x}' for x in vision.get('annotated_files',[])]
        with connect() as c:
            c.execute('''INSERT INTO inspections (id,created_at,updated_at,road_name,district,ward,road_type,latitude,longitude,reporter,contact,media_file,media_kind,annotated_files,last_repaired,traffic_level,water_exposure,measured_depth_cm,affected_length_m,affected_width_m,notes,vision_json,assessment_json)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',(
            rid,now,now,form.get('road_name',''),form.get('district',''),form.get('ward',''),form.get('road_type','Local street'),lat,lon,
            form.get('reporter',''),form.get('contact',''),filename,ext,json.dumps(ann),'',form.get('traffic_level','Medium'),form.get('water_exposure','Unknown'),
            num('measured_depth_cm'),num('estimated_affected_length_m'),num('estimated_affected_width_m'),form.get('notes',''),json.dumps(vision),json.dumps(assessment)))
        return redirect(url_for('inspection_detail',rid=rid))
    return render_template('new.html')

@app.route('/inspection/<rid>')
def inspection_detail(rid):
    with connect() as c: r=c.execute('SELECT * FROM inspections WHERE id=?',(rid,)).fetchone()
    if not r: abort(404)
    return render_template('detail.html',r=row_to_dict(r))

@app.route('/inspection/<rid>/delete',methods=['POST'])
def delete_inspection(rid):
    with connect() as c:
        raw=c.execute('SELECT media_file,annotated_files FROM inspections WHERE id=?',(rid,)).fetchone()
        if not raw: abort(404)
        media=raw['media_file']
        try: annotated=json.loads(raw['annotated_files'] or '[]')
        except (TypeError,ValueError): annotated=[]
        c.execute('DELETE FROM inspections WHERE id=?',(rid,))
    for name in [media,*annotated]:
        if not name: continue
        target=(UPLOAD/name).resolve()
        if target == UPLOAD.resolve() or UPLOAD.resolve() not in target.parents: continue
        if target.is_file(): target.unlink(missing_ok=True)
        elif target.is_dir():
            import shutil
            shutil.rmtree(target,ignore_errors=True)
    flash('Inspection deleted.','success')
    return redirect(url_for('dashboard'))

@app.route('/uploads/<path:name>')
def uploaded(name): return send_from_directory(UPLOAD,name)

@app.route('/inspection/<rid>/status',methods=['POST'])
def update_status(rid):
    status=request.form.get('status','Submitted')
    allowed={'Submitted','Under Review','Assigned','Repair Scheduled','In Progress','Completed','Closed'}
    if status not in allowed: abort(400)
    now=datetime.now(timezone.utc).isoformat(timespec='seconds')
    with connect() as c:
        r=c.execute('SELECT id FROM inspections WHERE id=?',(rid,)).fetchone()
        if not r: abort(404)
        started = now[:10] if status in ('In Progress','Completed','Closed') else None
        completed = now[:10] if status in ('Completed','Closed') else None
        verified = request.form.get('verified_by','').strip() or None
        last_repaired = request.form.get('last_repaired','').strip() or None
        def authority_num(key):
            value=request.form.get(key,'').strip()
            try: return float(value) if value else None
            except (ValueError,TypeError): return None
        depth=authority_num('measured_depth_cm')
        length=authority_num('affected_length_m')
        width=authority_num('affected_width_m')
        repair_method=request.form.get('repair_method','').strip() or None
        repair_material=request.form.get('repair_material','').strip() or None
        current=c.execute('SELECT vision_json,road_type,traffic_level,water_exposure FROM inspections WHERE id=?',(rid,)).fetchone()
        vision=json.loads(current['vision_json'] or '{}')
        updated_assessment=assess(vision,{'road_type':current['road_type'],'traffic_level':current['traffic_level'],
            'water_exposure':current['water_exposure'],'measured_depth_cm':depth,
            'estimated_affected_length_m':length,'estimated_affected_width_m':width})
        c.execute('UPDATE inspections SET status=?,assigned_to=?,official_notes=?,updated_at=?,repair_started=COALESCE(repair_started,?),repair_completed=COALESCE(?,repair_completed),verified_by=COALESCE(?,verified_by),last_repaired=?,measured_depth_cm=?,affected_length_m=?,affected_width_m=?,assessment_json=?,repair_method=?,repair_material=? WHERE id=?',
                  (status,request.form.get('assigned_to',''),request.form.get('official_notes',''),now,started,completed,verified,last_repaired,depth,length,width,json.dumps(updated_assessment),repair_method,repair_material,rid))
    flash('Inspection workflow updated.','success'); return redirect(url_for('inspection_detail',rid=rid))

@app.route('/inspection/<rid>/export.csv')
def export_csv(rid):
    with connect() as c: r=c.execute('SELECT * FROM inspections WHERE id=?',(rid,)).fetchone()
    if not r: abort(404)
    out=io.StringIO(); w=csv.writer(out); w.writerow(['Field','Value'])
    for k in r.keys(): w.writerow([k,r[k]])
    return make_response(( '\ufeff'+out.getvalue(),200,{'Content-Type':'text/csv; charset=utf-8','Content-Disposition':f'attachment; filename=RoadWatch_{rid}.csv'}))

@app.route('/inspection/<rid>/report.pdf')
def export_pdf(rid):
    with connect() as c: raw=c.execute('SELECT * FROM inspections WHERE id=?',(rid,)).fetchone()
    if not raw: abort(404)
    r=row_to_dict(raw); a=r['assessment']; v=r['vision']
    buff=io.BytesIO(); doc=SimpleDocTemplate(buff,pagesize=A4,rightMargin=18*mm,leftMargin=18*mm,topMargin=16*mm,bottomMargin=16*mm)
    styles=getSampleStyleSheet(); styles.add(ParagraphStyle(name='SmallGrey',parent=styles['BodyText'],textColor=colors.HexColor('#60736a'),fontSize=8,leading=11))
    styles.add(ParagraphStyle(name='CellText',parent=styles['BodyText'],fontSize=8,leading=10))
    def data_table(rows,widths):
        cells=[[Paragraph(escape(str(value)),styles['CellText']) for value in row] for row in rows]
        table=Table(cells,colWidths=widths,repeatRows=0)
        table.setStyle(TableStyle([('BACKGROUND',(0,0),(0,-1),colors.HexColor('#edf2ed')),('GRID',(0,0),(-1,-1),.4,colors.HexColor('#d7e0d8')),('PADDING',(0,0),(-1,-1),7),('VALIGN',(0,0),(-1,-1),'TOP')]))
        return table
    story=[Paragraph('ROADWATCH / ROAD DEFECT INSPECTION REPORT',styles['Title']),Paragraph(f"Reference RW-{rid} · Generated {datetime.now().strftime('%d %b %Y %H:%M')}",styles['SmallGrey']),Spacer(1,8*mm)]
    story += [Paragraph('1. LOCATION & SUBMISSION',styles['Heading2'])]
    location=f"{r['road_name'] or 'Unnamed road'}, {r['ward'] or 'Ward not supplied'}, {r['district'] or 'District not supplied'}"
    coords=f"{r['latitude']}, {r['longitude']}" if r['latitude'] is not None and r['longitude'] is not None else 'GPS not supplied'
    rows=[['Road / location',location],['Coordinates',coords],['Road type',r['road_type']],['Submitted',r['created_at']],['Workflow status',r['status']],['Evidence',r['media_file']]]
    story.append(data_table(rows,[42*mm,130*mm]))
    story += [Spacer(1,6*mm),Paragraph('2. COMPUTER-VISION SCREENING',styles['Heading2'])]
    rows=[['Detection method',v.get('method','Unknown')],['Peak detections in a sampled frame',str(v.get('detection_count_peak',0))],['Mean model confidence',str(v.get('mean_confidence',0))],['Frames sampled',str(v.get('frames_sampled',0))],['Visual model status','Trained detector loaded' if v.get('trained_detector') else 'Fallback screening only'],['Depth',a.get('depth_class','Not measured')],['Depth limitation',v.get('depth_note','')]]
    story.append(data_table(rows,[55*mm,117*mm]))
    story += [Spacer(1,6*mm),Paragraph('3. MAINTENANCE TRIAGE',styles['Heading2'])]
    rows=[['Triage index',f"{a.get('risk_index')}/100 — {a.get('risk_label')}"],['Damage category',a.get('severity')],['Urgency',a.get('urgency_tier')],['Planning repair window',a.get('repair_window')],['Re-inspection reminder',a.get('reinspection_due')],['Recommended action',a.get('recommended_action')],['Accident risk',a.get('accident_risk_statement')],['Remaining service life',a.get('service_life_statement')]]
    story.append(data_table(rows,[48*mm,124*mm]))
    if r['repair_completed']:
        forecast=r['repair_forecast']
        story += [Spacer(1,6*mm),Paragraph('4. POST-REPAIR FOLLOW-UP FORECAST',styles['Heading2'])]
        forecast_rows=[['Repair completed',r['repair_completed']],['Repair method',r.get('repair_method') or 'Not recorded'],['Material',r.get('repair_material') or 'Not recorded'],['Indicative review window',forecast.get('window','Unavailable')],['Confidence',forecast.get('confidence','Low')],['Adjustment basis',forecast.get('basis','')],['Limitations',forecast.get('note','')]]
        story.append(data_table(forecast_rows,[48*mm,124*mm]))
    story += [Spacer(1,6*mm),Paragraph('5. FIELD OBSERVATION & AUTHORITY REVIEW',styles['Heading2']),Paragraph(escape(r['notes'] or 'No field observations supplied.'),styles['BodyText']),Spacer(1,3*mm),Paragraph(escape('Authority field measurements: depth '+str(r['measured_depth_cm'] if r['measured_depth_cm'] is not None else 'Not recorded')+' cm; affected length '+str(r['affected_length_m'] if r['affected_length_m'] is not None else 'Not recorded')+' m; affected width '+str(r['affected_width_m'] if r['affected_width_m'] is not None else 'Not recorded')+' m; last repaired '+str(r['last_repaired'] or 'Not recorded')),styles['BodyText']),Spacer(1,3*mm),Paragraph(escape(r['official_notes'] or 'No official review notes entered.'),styles['BodyText']),Spacer(1,6*mm),Paragraph('IMPORTANT: This document is a decision-support screening record, not an engineering certificate. Depth, crash probability, repair duration and remaining pavement life cannot be reliably established from an ordinary single-camera photo/video alone. Verify dimensions, depth, drainage, pavement structure, traffic exposure and work scope through a qualified field survey before issuing a government work order.',styles['SmallGrey'])]
    doc.build(story); buff.seek(0)
    return make_response((buff.read(),200,{'Content-Type':'application/pdf','Content-Disposition':f'attachment; filename=RoadWatch_{rid}.pdf'}))


@app.route('/inspection/<rid>/send',methods=['POST'])
def send_to_authority(rid):
    recipient=os.getenv('GOVERNMENT_EMAIL','').strip()
    required=['SMTP_HOST','SMTP_USER','SMTP_PASSWORD']
    if not recipient or not all(os.getenv(x) for x in required):
        flash('Authority email is not configured. Set GOVERNMENT_EMAIL, SMTP_HOST, SMTP_USER and SMTP_PASSWORD in the environment before sending.','error')
        return redirect(url_for('inspection_detail',rid=rid))
    with connect() as c: exists=c.execute('SELECT id FROM inspections WHERE id=?',(rid,)).fetchone()
    if not exists: abort(404)
    pdf_response=export_pdf(rid)
    if pdf_response.status_code!=200: abort(404)
    with connect() as c: raw=c.execute('SELECT * FROM inspections WHERE id=?',(rid,)).fetchone()
    out=io.StringIO(); writer=csv.writer(out); writer.writerow(['Field','Value'])
    for key in raw.keys(): writer.writerow([key,raw[key]])
    msg=EmailMessage(); msg['Subject']=f'RoadWatch inspection report RW-{rid}'; msg['From']=os.getenv('SMTP_USER'); msg['To']=recipient
    msg.set_content(f'Please find attached the RoadWatch inspection report RW-{rid} for authority review. This is an automated decision-support record and requires field engineering verification.')
    msg.add_attachment(pdf_response.get_data(),maintype='application',subtype='pdf',filename=f'RoadWatch_{rid}.pdf')
    msg.add_attachment(('\ufeff'+out.getvalue()).encode('utf-8'),maintype='text',subtype='csv',filename=f'RoadWatch_{rid}.csv')
    try:
        with smtplib.SMTP(os.getenv('SMTP_HOST'),int(os.getenv('SMTP_PORT','587')),timeout=20) as server:
            server.starttls(); server.login(os.getenv('SMTP_USER'),os.getenv('SMTP_PASSWORD')); server.send_message(msg)
        flash('Report email sent to the configured authority address.','success')
    except Exception as exc:
        flash(f'Email delivery failed: {exc}','error')
    return redirect(url_for('inspection_detail',rid=rid))

@app.route('/api/inspections')
def api_inspections():
    with connect() as c: rows=c.execute('SELECT * FROM inspections ORDER BY created_at DESC').fetchall()
    result=[]
    for raw in rows:
        r=row_to_dict(raw); result.append({'id':r['id'],'created_at':r['created_at'],'road_name':r['road_name'],'district':r['district'],'latitude':r['latitude'],'longitude':r['longitude'],'status':r['status'],**r['assessment']})
    return jsonify(result)

@app.route('/health')
def health(): return jsonify({'status':'ok','database':DB.exists()})

init_db()
if __name__=='__main__':
    app.run(host='0.0.0.0',port=int(os.getenv('PORT',7860)),debug=False)
