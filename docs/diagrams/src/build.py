import subprocess, os
from common import *
D = {}

D['01_system_architecture'] = '''digraph G {
rankdir=BT; compound=true; newrank=true;
''' + HDR + '''
labelloc=t; label=<<B>Figure 1 - AquaTrace layered architecture (PROPOSED)</B>>; fontsize=14;
subgraph cluster_data { label="DATA LAYER"; style="rounded"; color="#888888"; fontsize=11;
  archive [label="Original CSV archive\\nread-only, SHA-256"];
  postgis [label="PostgreSQL + PostGIS\\nstations, series, results", fillcolor="''' + ACC + '''", penwidth=1.6];
  models [label="Models and reports\\nversions, outputs"];
}
subgraph cluster_proc { label="PROCESSING LAYER"; style="rounded"; color="#888888"; fontsize=11;
  validation [label="1-2 Acquisition and\\nValidation"];
  prep [label="3 Preprocessing"];
  bigdata [label="4 Big Data processing\\nchunked Pandas, optional PySpark"];
  geo [label="5 Geospatial integration\\nGeoPandas, PostGIS"];
  rain [label="7 Rainfall features\\nmonthly, seasonal, lagged"];
}
subgraph cluster_an { label="ANALYTICS LAYER"; style="rounded"; color="#888888"; fontsize=11;
  trend [label="6 Trend and seasonal\\nanalysis"];
  depl [label="8, 11 Depletion and\\nwater stress indicators"];
  pred [label="9 Prediction\\nRF, XGBoost, baselines"];
  xai [label="10 Explainability\\nSHAP"];
}
subgraph cluster_pres { label="PRESENTATION LAYER"; style="rounded"; color="#888888"; fontsize=11;
  api [label="FastAPI service\\nREST, OpenAPI"];
  dash [label="12 Streamlit + Plotly\\ndashboard"];
  rep [label="13 Report generation\\nPDF, CSV"];
}
archive -> validation [label="originals"];
validation -> prep; prep -> bigdata [style=dashed]; prep -> geo; prep -> rain;
{rank=same; validation; prep; bigdata; geo; rain;}
validation -> postgis [constraint=false, label="staged rows"];
geo -> postgis [dir=both, constraint=false];
postgis -> trend [ltail=cluster_data, lhead=cluster_an, label="cleaned series and features"];
cluster_an -> postgis [style=invis];
trend -> api [ltail=cluster_an, lhead=cluster_pres, label="analytic results"];
pred -> models [constraint=false, label="model versions"];
}'''

D['02_technology_stack'] = '''digraph G {
rankdir=BT; compound=true; newrank=true;
''' + HDR + '''
labelloc=t; label=<<B>Figure 1a - Open-source technology stack</B>>; fontsize=14;
node [shape=box, style="rounded,filled", fillcolor="#FFFFFF", width=1.9];
subgraph cluster_data { label="Data"; color="#888888"; style=rounded;
  pg [label="PostgreSQL\\nrelational store"]; pgis [label="PostGIS\\nspatial queries", fillcolor="''' + ACC + '''"]; pq [label="Parquet\\nstaging files"]; }
subgraph cluster_proc { label="Processing"; color="#888888"; style=rounded;
  py [label="Python 3.11\\nlanguage"]; pd [label="Pandas\\ntables"]; np [label="NumPy\\narrays"]; gp [label="GeoPandas\\nspatial joins"]; sp [label="PySpark\\noptional", style="rounded,dashed"]; }
subgraph cluster_an { label="Analytics"; color="#888888"; style=rounded;
  sk [label="scikit-learn\\nbaselines, Random Forest"]; xg [label="XGBoost\\ngradient boosting"]; sh [label="SHAP\\nexplanations"]; }
subgraph cluster_if { label="Interface"; color="#888888"; style=rounded;
  st [label="Streamlit\\ndashboard pages"]; pl [label="Plotly\\ninteractive charts"]; fa [label="FastAPI\\nREST service"]; }
pg -> py [style=invis, ltail=cluster_data, lhead=cluster_proc];
py -> sk [style=invis, ltail=cluster_proc, lhead=cluster_an];
sk -> st [style=invis, ltail=cluster_an, lhead=cluster_if];
}'''

D['03_deployment'] = '''digraph G {
rankdir=LR; compound=true;
''' + HDR + '''
labelloc=t; label=<<B>Figure 2 - Deployment architecture (single host, PROPOSED)</B>>; fontsize=14;
browser [shape=box, style="filled", fillcolor="#F3F3F3", label="Browser\\nResearcher / Analyst"];
subgraph cluster_host { label="Single host - Docker Compose"; style="rounded,dashed"; color="#888888";
  dash [label="Dashboard container\\nStreamlit + Plotly"];
  api [label="API container\\nFastAPI"];
  db [label="Database container\\nPostgreSQL + PostGIS", fillcolor="''' + ACC + '''", penwidth=1.6];
  pipe [label="Pipeline jobs\\nPython batch runs"];
  raw [label="Raw archive volume\\nread-only", shape=cylinder, style="filled", fillcolor="#FFFFFF"];
}
browser -> dash [label="HTTP"]; dash -> api [label="REST"]; api -> db [label="SQL"];
pipe -> db [label="loads"]; pipe -> raw [label="reads originals"];
}'''

def dfd0():
    return '''digraph G {
rankdir=LR;
''' + HDR + '''
labelloc=t; label=<<B>Figure 3 - Level 0 data flow diagram (context)</B>>; fontsize=14;
''' + entity('analyst','Researcher /\\nData Analyst') + entity('admin','Administrator') + entity('portals','Official data portals\\n(CGWB, NWIC, India-WRIS,\\nIMD, NASA POWER)') + proc('p0','0','AquaTrace\\nanalytics system') + '''
p0 [fillcolor="''' + ACC + '''"];
analyst -> p0 [label="requests"]; p0 -> analyst [label="charts, maps, predictions,\\nexplanations, reports"];
admin -> p0 [label="load jobs"]; p0 -> admin [label="quality reports"];
portals -> p0 [label="original CSV files"];
}'''
D['04_dfd_level0'] = dfd0()

D['05_dfd_level1'] = '''digraph G {
rankdir=TB; newrank=true;
''' + HDR + '''
labelloc=t; label=<<B>Figure 4 - Level 1 data flow diagram</B>>; fontsize=14;
''' + entity('portals','Official data\\nportals') + entity('admin','Administrator') + entity('analyst','Researcher /\\nAnalyst') + '''
''' + proc('p1','1.0','Validate and archive') + proc('p2','2.0','Preprocess and integrate') + proc('p3','3.0','Analyse groundwater') + proc('p4','4.0','Predict and explain') + proc('p5','5.0','Serve and visualise') + proc('p6','6.0','Generate reports') + '''
''' + store('d1','D1 Raw archive') + store('d2','D2 PostgreSQL + PostGIS database') + '''
portals -> p1 [label="CSV files"]; admin -> p1 [label="load jobs"];
p1 -> d1 [label="originals"]; p1 -> d2 [label="quality reports,\\nstaged rows"];
d2 -> p2 [dir=both, label="staged / clean tables"];
d2 -> p3 [dir=both, label="series / results"];
d2 -> p4 [dir=both, label="features / models"];
d2 -> p5 [dir=both, label="read results"];
d2 -> p6 [dir=both, label="read results"];
analyst -> p5 [dir=both, label="requests / results"];
p5 -> admin [label="quality dashboard"];
p6 -> analyst [label="reports"];
{rank=same; portals; admin; analyst;}
{rank=same; p1; p2; p3; p4; p5; p6;}
p1 -> p2 -> p3 -> p4 -> p5 -> p6 [style=invis];
{rank=same; d1; d2;}
}'''

D['06_dfd_level2_process_2'] = '''digraph G {
rankdir=LR; newrank=true;
''' + HDR + '''
labelloc=t; label=<<B>Figure 5 - Level 2 data flow diagram of process 2.0 (preprocess and integrate)</B>>; fontsize=14;
''' + store('din','D2 validated staged rows (from 1.0)') + proc('p21','2.1','Standardise dates<BR/>and district IDs') + proc('p22','2.2','Resolve station identity<BR/>(name + lat + lon)') + proc('p23','2.3','Flag sentinels<BR/>and duplicates') + proc('p24','2.4','Spatial join to<BR/>district polygons') + proc('p25','2.5','Aggregate in time<BR/>(monthly, seasonal)') + store('dout','D2 database') + '''
din -> p21; p21 -> p22 [label="ISO dates"]; p22 -> p23 [label="station IDs"]; p23 -> p24 [label="flagged rows"]; p24 -> p25 [label="joined rows"]; p25 -> dout [label="monthly series"];
}'''

D['07_dfd_level2_process_4'] = '''digraph G {
rankdir=LR; newrank=true;
''' + HDR + '''
labelloc=t; label=<<B>Figure 5a - Level 2 data flow diagram of process 4.0 (predict and explain)</B>>; fontsize=14;
''' + store('din','D2 staged series and rainfall features') + proc('p41','4.1','Build features<BR/>past data only') + proc('p42','4.2','Check suitability<BR/>gate per station') + proc('p43','4.3','Train models<BR/>baselines, RF, XGBoost') + proc('p44','4.4','Evaluate<BR/>chronological test') + proc('p45','4.5','Explain<BR/>SHAP') + store('dout','D2 database') + '''
din -> p41; p41 -> p42 [label="feature table"]; p42 -> p43 [label="approved stations"]; p43 -> p44 [label="fitted models"]; p44 -> p45 [label="models that pass\\nbaseline comparison"];
p44 -> dout [label="predictions, metrics"]; p45 -> dout [label="SHAP values"];
}'''

D['08_use_cases'] = '''digraph G {
rankdir=LR; compound=true; newrank=true;
''' + HDR + '''
labelloc=t; label=<<B>Figure 6 - Use case diagram (PROPOSED)</B>>; fontsize=14;
edge [dir=none];
analyst [shape=box, style="filled", fillcolor="#F3F3F3", label="Researcher /\\nData Analyst"];
admin [shape=box, style="filled", fillcolor="#F3F3F3", label="Administrator"];
subgraph cluster_sys { label="AquaTrace"; style="rounded,dashed"; color="#888888";
 node [shape=ellipse, style=filled, fillcolor="#FFFFFF"];
 uc03 [label="UC-03 Explore\\ngroundwater data"]; uc04 [label="UC-04 Analyse\\ntrends, seasons"]; uc05 [label="UC-05 Run\\nprediction"];
 uc06 [label="UC-06 View SHAP\\nexplanation"]; uc07 [label="UC-07 View water\\nstress indicators"]; uc08 [label="UC-08 Generate and\\ndownload reports"];
 uc01 [label="UC-01 Load and\\nregister datasets"]; uc02 [label="UC-02 Review\\ndata quality"]; uc09 [label="UC-09 Manage\\nusers and roles"];
}
analyst -> uc03; analyst -> uc04; analyst -> uc05; analyst -> uc06; analyst -> uc07; analyst -> uc08;
uc01 -> admin; uc02 -> admin; uc09 -> admin;
}'''

tables = {
 'districts':('district_id PK|name|lgd_code|alt_names|geom|valid_from, valid_to'),
 'monitoring_stations':('station_id PK|station_key|network|station_name|district_id FK|geom|well_type, well_use|well_depth_m'),
 'groundwater_observations':('obs_id PK|station_id FK|dataset_id FK|source_row|observed_at|depth_bgl_m|raw_value|quality_flag'),
 'rainfall_stations':('rain_station_id PK|name|kind|district_id FK|geom|dataset_id FK'),
 'rainfall_observations':('rain_obs_id PK|rain_station_id FK|dataset_id FK|observed_on|rainfall_mm|product|record_semantics'),
 'environmental_observations':('env_obs_id PK|variable|spatial_ref_id|observed_on|value, unit|dataset_id FK'),
 'dataset_sources':('source_id PK|publisher|official_source_url|download_url|licence_text|status_label'),
 'datasets':('dataset_id PK|dataset_code|source_id FK|original_filename|sha256|row_count|archive_path|validation_status'),
 'data_quality_reports':('report_id PK|dataset_id FK|metric|scope|value|detail'),
 'model_metadata':('model_id PK|algorithm|target_definition|feature_list|train_end, validation_end, test_end|random_seed|metrics|code_version'),
 'prediction_results':('prediction_id PK|model_id FK|station_id FK|target_date|predicted_depth_m|observed_depth_m|split'),
 'shap_explanations':('explanation_id PK|prediction_id FK|model_id FK|feature_name|shap_value|feature_value|base_value'),
 'analytical_reports':('report_id PK|report_type|district_id FK|parameters|dataset_ids, model_ids|file_path'),
}
def tbl(name, cols):
    rows = ''.join(f'<TR><TD ALIGN="LEFT" BORDER="0">{c}</TD></TR>' for c in cols.split('|'))
    return f'{name} [shape=plaintext, style="", label=<<TABLE BORDER="1" CELLBORDER="0" CELLSPACING="0" CELLPADDING="3" COLOR="#555555"><TR><TD BGCOLOR="{ACC}"><B>{name}</B></TD></TR>{rows}</TABLE>>];'
er = '''digraph G {
rankdir=LR; newrank=true;
''' + HDR + '''
labelloc=t; label=<<B>Figure 7 - Entity-relationship diagram (PROPOSED schema, Section 17)</B>>; fontsize=14;
edge [dir=both, arrowtail=tee, arrowhead=crow];
node [fontsize=10];
''' + '\n'.join(tbl(k,v) for k,v in tables.items()) + '''
dataset_sources -> datasets; datasets -> data_quality_reports; datasets -> groundwater_observations; datasets -> rainfall_observations; datasets -> rainfall_stations; datasets -> environmental_observations;
districts -> monitoring_stations; districts -> rainfall_stations; districts -> analytical_reports;
monitoring_stations -> groundwater_observations; monitoring_stations -> prediction_results;
rainfall_stations -> rainfall_observations;
model_metadata -> prediction_results; model_metadata -> shap_explanations; prediction_results -> shap_explanations;
}'''
D['09_entity_relationship'] = er

os.makedirs('..', exist_ok=True)
SKIP={'01_system_architecture','02_technology_stack','03_deployment','08_use_cases'}  # drawn by build_svg.py
for name, dot in D.items():
    if name in SKIP: continue
    open(f'{name}.dot','w').write(dot)
    for fmt in ('svg','png'):
        r = subprocess.run(['dot','-T'+fmt,f'{name}.dot','-o',f'../{name}.{fmt}','-Gdpi=150' if fmt=='png' else '-Gdpi=96'],capture_output=True,text=True)
        if r.returncode: print(name,fmt,r.stderr[:400])
print('done')
