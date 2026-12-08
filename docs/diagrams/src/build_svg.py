from svgkit import *
OUT='..'
# 01 architecture
s=S(760,404,'Figure 1 - AquaTrace layered architecture (PROPOSED)')
s.text(24,34,'Figure 1 - AquaTrace layered architecture (PROPOSED)',15,600)
bands=[(52,'Presentation'),(140,'Analytics'),(228,'Processing'),(316,'Data')]
for y,n in bands: s.rect(24,y,712,64,8,'none',GRID,1); s.text(36,y+37,n,13,600)
s.box(150,62,170,44,'Streamlit + Plotly','dashboard (module 12)'); s.box(332,62,130,44,'Reports','PDF, CSV (module 13)'); s.box(474,62,250,44,'FastAPI service','REST endpoints, OpenAPI schema')
for i,(n,sub) in enumerate([('Trend analysis','seasonal, trend (6)'),('Indicators','depletion, stress (8, 11)'),('Prediction','RF, XGBoost (9)'),('Explainability','SHAP (10)')]):
    s.box(150+i*146,150,130,44,n,sub)
for i,(n,sub) in enumerate([('Validation','modules 1-2'),('Preprocessing','module 3'),('Geospatial','module 5'),('Rainfall','module 7')]):
    s.box(150+i*146,238,130,44,n,sub)
s.box(150,326,176,44,'Original CSV archive','read-only, SHA-256'); s.box(342,326,176,44,'PostgreSQL + PostGIS','series and results (14)',main=True); s.box(534,326,176,44,'Models and reports','versions, outputs')
for y,lab in [(140,'analytic results'),(228,'features and series'),(316,'validated, staged data')]:
    s.path(f'M430 {y}V{y-24}',arrow=True); s.text(442,y-8,lab,11.5,400,'start',QUIET)
s.text(24,394,'Module 4 (Big Data processing) runs in the processing layer with chunked Pandas; PySpark is optional (Section 14.3).',10.5,400,'start',QUIET)
s.text(24,410,'Analytics modules also write their results back to the database.',10.5,400,'start',QUIET)
s.h=420; s.save(f'{OUT}/01_system_architecture.svg')
# 02 stack
s=S(760,352,'Figure 1a - Open-source technology stack')
s.text(24,34,'Figure 1a - Open-source technology stack',15,600)
for y,n in [(90,'Interface'),(162,'Analytics'),(234,'Processing'),(306,'Data')]: s.text(24,y,n,13,600)
for i,(n,sub) in enumerate([('Streamlit','dashboard pages'),('Plotly','interactive charts'),('FastAPI','REST service')]): s.box(150+i*200,56,186,56,n,sub)
for i,(n,sub) in enumerate([('scikit-learn','baselines, Random Forest'),('XGBoost','gradient boosting'),('SHAP','explanations')]): s.box(150+i*200,128,186,56,n,sub)
for i,(n,sub,d) in enumerate([('Python','language',None),('Pandas','tables',None),('NumPy','arrays',None),('GeoPandas','spatial joins',None),('PySpark','optional','4 4')]): s.box(150+i*120,200,106,56,n,sub,dash=d)
for i,(n,sub,m) in enumerate([('PostgreSQL','relational store',False),('PostGIS','spatial queries',True),('Parquet','staging files',False)]): s.box(150+i*200,272,186,56,n,sub,main=m)
s.save(f'{OUT}/02_technology_stack.svg')
# 03 deployment
s=S(760,300,'Figure 2 - Deployment architecture (single host, PROPOSED)')
s.text(24,34,'Figure 2 - Deployment architecture (single host, PROPOSED)',15,600)
s.rect(176,52,560,224,8,'none',GRID,1.25,'4 4'); s.text(192,76,'Single host, Docker Compose (PROPOSED)',11.5,600,'start',QUIET)
s.box(24,118,120,56,'Browser','Researcher')
s.box(196,84,150,56,'Dashboard','Streamlit + Plotly'); s.box(386,84,150,56,'API','FastAPI'); s.box(566,84,160,56,'Database','PostgreSQL + PostGIS',main=True)
s.box(386,196,150,56,'Pipeline jobs','Python batch runs'); s.box(196,196,150,56,'Raw archive','read-only volume')
for d,lab,x,y in [('M144 112H196','HTTP',170,104),('M346 112H386','REST',366,104),('M536 112H566','SQL',551,104),('M386 224H346','reads',366,216)]:
    s.path(d,arrow=True); s.text(x,y,lab,11.5,400,'middle',QUIET)
s.path('M536 224H646V140',arrow=True); s.text(656,190,'loads',11.5,400,'start',QUIET)
s.save(f'{OUT}/03_deployment.svg')
# 08 use cases
s=S(760,452,'Figure 6 - Use case diagram (PROPOSED)')
s.text(24,34,'Figure 6 - Use case diagram (PROPOSED)',15,600)
s.rect(170,52,420,376,8,'none',GRID,1.25,'4 4'); s.text(186,74,'AquaTrace (PROPOSED)',11.5,600,'start',QUIET)
s.rect(24,222,110,60,4,'#f3f3f3'); s.text(79,248,'Researcher /',13,400,'middle'); s.text(79,266,'Data Analyst',13,400,'middle')
s.rect(626,140,110,56,4,'#f3f3f3'); s.text(681,173,'Administrator',13,400,'middle')
L=[('UC-03 Explore','groundwater data'),('UC-04 Analyse','trends, seasons'),('UC-05 Run','prediction'),('UC-06 View SHAP','explanation'),('UC-07 View water','stress indicators'),('UC-08 Generate and','download reports')]
for i,(a,b) in enumerate(L):
    cy=112+56*i; s.path(f'M134 252L197 {cy}'); s.ellipse(285,cy,88,24); s.text(285,cy-2,a,11.5,400,'middle'); s.text(285,cy+14,b,11.5,400,'middle')
R=[('UC-01 Load and','register datasets'),('UC-02 Review','data quality'),('UC-09 Manage','users and roles')]
for i,(a,b) in enumerate(R):
    cy=112+56*i; s.path(f'M626 168L563 {cy}'); s.ellipse(475,cy,88,24); s.text(475,cy-2,a,11.5,400,'middle'); s.text(475,cy+14,b,11.5,400,'middle')
s.save(f'{OUT}/08_use_cases.svg')
# 10 schedule
rows=[('lit','Literature review',1,3),('acq','Dataset acquisition',1,4),('val','Validation, provenance',3,6),('db','Database and ETL',5,8),('geo','Geospatial integration',7,9),('ana','Groundwater, rainfall analysis',8,10),('gate','Suitability gate',11,11),('ml','Machine learning',11,14),('shap','SHAP explainability',13,15),('app','FastAPI and Streamlit',13,18),('test','Testing, final report',17,20)]
s=S(760,400,'Figure 8 - Project schedule')
s.text(24,28,'Figure 8 - Modelling starts only after the week 11 suitability gate',15,600)
s.text(24,48,'Assumed 20-week plan; week 1 starts Sunday 06 December 2026; adjust to the institution calendar',11.5,400,'start',QUIET)
X=lambda w:196+(w-1)*23
Y=lambda i:104+26*i
for w in range(1,20,2):
    s.path(f'M{X(w)} 88V376',stroke=GRID,sw=1); s.text(X(w),78,f'W{w}',11.5,400,'middle',QUIET)
s.path('M196 88H656')
for i,(k,n,a,b) in enumerate(rows):
    y=Y(i); s.text(24,y+4,n,13,600 if k=='gate' else 400)
    if a==b:
        x=X(a); s.items.append(f'<path d="M{x} {y-8}l8 8l-8 8l-8 -8z" fill="{ACC}"/>'); s.text(x+14,y+4,f'W{a}',11.5,600)
    else:
        s.rect(X(a),y-7,X(b+1)-X(a),14,7,'#e5e7eb',EDGE,1.25); s.text(X(b+1)+8,y+4,f'W{a}\u2013W{b}',11.5,400,'start',QUIET)
gi=6; s.path(f'M{X(11)} {Y(gi)+8}V{Y(gi+1)-7}',dash='4 4',stroke=ACC)
s.save(f'{OUT}/10_project_schedule.svg')
print('ok')
