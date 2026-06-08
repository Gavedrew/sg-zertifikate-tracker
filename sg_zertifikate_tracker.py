"""
SG Zertifikate — Product Tracker Dashboard
Developed by Mathis Sebilleau | June 2026
Prototype for SG CIB Public Distribution Product Management
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import dash
from dash import dcc, html, dash_table
from dash.dependencies import Input, Output
import warnings
warnings.filterwarnings('ignore')

# ─────────────────────────────────────────
# 1. SIMULATED PRODUCT DATABASE
# ─────────────────────────────────────────
np.random.seed(42)
today = datetime.today()

def generate_products(n=120):
    product_types = ['Turbo Call', 'Turbo Put', 'Bonus Certificate',
                     'Discount Certificate', 'Reverse Convertible', 'Warrant Call', 'Warrant Put']
    
    underlyings = {
        'DAX':     18500, 'BMW':    82.4, 'Volkswagen': 105.2,
        'SAP':     198.3, 'Siemens': 178.6, 'NVIDIA': 124.5,
        'ASML':    695.0, 'Bayer':   28.3, 'Deutsche Bank': 17.8,
        'Allianz': 310.5
    }

    records = []
    for i in range(n):
        ptype     = np.random.choice(product_types, p=[.22,.18,.15,.15,.12,.10,.08])
        udl_name  = np.random.choice(list(underlyings.keys()))
        spot0     = underlyings[udl_name]

        # Random spot move since inception
        spot_now  = spot0 * np.random.uniform(0.72, 1.28)

        # Barrier logic by product type
        if ptype in ['Turbo Call', 'Warrant Call']:
            barrier   = spot0 * np.random.uniform(0.72, 0.92)
            direction = 'Call'
        elif ptype in ['Turbo Put', 'Warrant Put']:
            barrier   = spot0 * np.random.uniform(1.08, 1.28)
            direction = 'Put'
        elif ptype == 'Bonus Certificate':
            barrier   = spot0 * np.random.uniform(0.55, 0.75)
            direction = 'Call'
        elif ptype == 'Discount Certificate':
            barrier   = spot0 * np.random.uniform(0.75, 0.90)
            direction = 'Call'
        else:  # Reverse Convertible
            barrier   = spot0 * np.random.uniform(0.70, 0.85)
            direction = 'Call'

        # Expiry
        days_to_expiry = int(np.random.exponential(180))
        days_to_expiry = max(1, min(days_to_expiry, 730))
        expiry_date    = today + timedelta(days=days_to_expiry)

        # Daily volume (EUR)
        volume = np.random.lognormal(10, 1.5)

        # Barrier proximity
        if direction == 'Call':
            prox = (spot_now - barrier) / spot_now * 100
        else:
            prox = (barrier - spot_now) / spot_now * 100

        # Knock-out flag
        knocked_out = (direction == 'Call' and spot_now <= barrier) or \
                      (direction == 'Put'  and spot_now >= barrier)

        records.append({
            'Product ID':       f'SG{10000+i:05d}',
            'Type':             ptype,
            'Underlying':       udl_name,
            'Spot (Initial)':   round(spot0, 2),
            'Spot (Current)':   round(spot_now, 2),
            'Barrier':          round(barrier, 2),
            'Barrier Proximity (%)': round(prox, 1),
            'Days to Expiry':   days_to_expiry,
            'Expiry Date':      expiry_date.strftime('%Y-%m-%d'),
            'Daily Volume (€)': round(volume, 0),
            'Direction':        direction,
            'Status':           'Knocked Out' if knocked_out else 'Active',
        })

    return pd.DataFrame(records)

df = generate_products(120)

# ─────────────────────────────────────────
# 2. ALERT THRESHOLDS
# ─────────────────────────────────────────
BARRIER_ALERT_PCT  = 10   # < 10% from barrier → alert
EXPIRY_ALERT_DAYS  = 30   # < 30 days to expiry → alert

df['Barrier Alert']  = df['Barrier Proximity (%)'] < BARRIER_ALERT_PCT
df['Expiry Alert']   = df['Days to Expiry'] <= EXPIRY_ALERT_DAYS
df['Any Alert']      = df['Barrier Alert'] | df['Expiry Alert'] | (df['Status'] == 'Knocked Out')

# ─────────────────────────────────────────
# 3. COLOUR HELPERS
# ─────────────────────────────────────────
SG_RED   = '#E60028'
SG_DARK  = '#1a1a2e'
GRAY     = '#f5f5f5'
ORANGE   = '#FF8C00'
GREEN    = '#28a745'
YELLOW   = '#FFC107'

def row_color(row):
    if row['Status'] == 'Knocked Out': return SG_RED
    if row['Barrier Alert']:           return ORANGE
    if row['Expiry Alert']:            return YELLOW
    return GREEN

df['Row Color'] = df.apply(row_color, axis=1)

# ─────────────────────────────────────────
# 4. DASH APP
# ─────────────────────────────────────────
app = dash.Dash(__name__, title='SG Zertifikate — Product Tracker')

# KPI cards
def kpi_card(title, value, color):
    return html.Div([
        html.P(title, style={'margin':0,'fontSize':'12px','color':'#888','fontFamily':'Helvetica'}),
        html.H2(value, style={'margin':0,'color':color,'fontFamily':'Helvetica Neue','fontWeight':'700'}),
    ], style={
        'background':'white','borderRadius':'8px','padding':'16px 20px',
        'boxShadow':'0 2px 8px rgba(0,0,0,.08)','minWidth':'160px','flex':'1'
    })

app.layout = html.Div(style={'backgroundColor':GRAY,'minHeight':'100vh','fontFamily':'Helvetica, Arial'}, children=[

    # ── HEADER ──────────────────────────────
    html.Div(style={'backgroundColor':SG_RED,'padding':'18px 32px','display':'flex','alignItems':'center','justifyContent':'space-between'}, children=[
        html.Div([
            html.H1('SG Zertifikate', style={'color':'white','margin':0,'fontSize':'22px','fontWeight':'700'}),
            html.P('Product Tracker Dashboard — Public Distribution', style={'color':'rgba(255,255,255,.75)','margin':0,'fontSize':'12px'}),
        ]),
        html.Div([
            html.P(f'Last updated: {today.strftime("%d %b %Y %H:%M")}',
                   style={'color':'rgba(255,255,255,.8)','margin':0,'fontSize':'11px','textAlign':'right'}),
            html.P('Developed by Mathis Sebilleau',
                   style={'color':'rgba(255,255,255,.5)','margin':0,'fontSize':'10px','textAlign':'right'}),
        ])
    ]),

    # ── FILTERS ────────────────────────────
    html.Div(style={'padding':'16px 32px','backgroundColor':'white','borderBottom':'1px solid #e0e0e0',
                    'display':'flex','gap':'24px','flexWrap':'wrap','alignItems':'center'}, children=[
        html.Div([
            html.Label('Product Type', style={'fontSize':'11px','color':'#666','display':'block','marginBottom':'4px'}),
            dcc.Dropdown(
                id='filter-type',
                options=[{'label':'All Types','value':'ALL'}] + [{'label':t,'value':t} for t in sorted(df['Type'].unique())],
                value='ALL', clearable=False,
                style={'width':'200px','fontSize':'13px'}
            ),
        ]),
        html.Div([
            html.Label('Underlying', style={'fontSize':'11px','color':'#666','display':'block','marginBottom':'4px'}),
            dcc.Dropdown(
                id='filter-udl',
                options=[{'label':'All Underlyings','value':'ALL'}] + [{'label':u,'value':u} for u in sorted(df['Underlying'].unique())],
                value='ALL', clearable=False,
                style={'width':'180px','fontSize':'13px'}
            ),
        ]),
        html.Div([
            html.Label('Show Only', style={'fontSize':'11px','color':'#666','display':'block','marginBottom':'4px'}),
            dcc.Dropdown(
                id='filter-alert',
                options=[
                    {'label':'All Products','value':'ALL'},
                    {'label':'🔴 Near Barrier (<10%)','value':'BARRIER'},
                    {'label':'🟡 Expiring Soon (<30d)','value':'EXPIRY'},
                    {'label':'⚫ Knocked Out','value':'KO'},
                    {'label':'⚠️ Any Alert','value':'ANY'},
                ],
                value='ALL', clearable=False,
                style={'width':'220px','fontSize':'13px'}
            ),
        ]),
    ]),

    # ── KPI ROW ─────────────────────────────
    html.Div(id='kpi-row', style={'display':'flex','gap':'16px','padding':'20px 32px','flexWrap':'wrap'}),

    # ── CHARTS ROW ──────────────────────────
    html.Div(style={'display':'flex','gap':'16px','padding':'0 32px 16px','flexWrap':'wrap'}, children=[
        html.Div(dcc.Graph(id='chart-type',  config={'displayModeBar':False}),
                 style={'flex':'1','minWidth':'300px','background':'white','borderRadius':'8px','boxShadow':'0 2px 8px rgba(0,0,0,.06)','padding':'8px'}),
        html.Div(dcc.Graph(id='chart-barrier', config={'displayModeBar':False}),
                 style={'flex':'2','minWidth':'400px','background':'white','borderRadius':'8px','boxShadow':'0 2px 8px rgba(0,0,0,.06)','padding':'8px'}),
    ]),

    # ── TABLE ───────────────────────────────
    html.Div(style={'padding':'0 32px 32px'}, children=[
        html.Div(style={'background':'white','borderRadius':'8px','boxShadow':'0 2px 8px rgba(0,0,0,.06)','padding':'16px'}, children=[
            html.H3('Outstanding Products', style={'margin':'0 0 12px','fontSize':'15px','color':SG_DARK}),
            html.Div(id='product-table')
        ])
    ]),
])

# ─────────────────────────────────────────
# 5. CALLBACKS
# ─────────────────────────────────────────
@app.callback(
    [Output('kpi-row','children'),
     Output('chart-type','figure'),
     Output('chart-barrier','figure'),
     Output('product-table','children')],
    [Input('filter-type','value'),
     Input('filter-udl','value'),
     Input('filter-alert','value')]
)
def update(ftype, fudl, falert):
    d = df.copy()
    if ftype  != 'ALL': d = d[d['Type']       == ftype]
    if fudl   != 'ALL': d = d[d['Underlying'] == fudl]
    if falert == 'BARRIER': d = d[d['Barrier Alert']]
    elif falert == 'EXPIRY': d = d[d['Expiry Alert']]
    elif falert == 'KO':     d = d[d['Status'] == 'Knocked Out']
    elif falert == 'ANY':    d = d[d['Any Alert']]

    n_total  = len(d)
    n_ko     = (d['Status'] == 'Knocked Out').sum()
    n_barrier= d['Barrier Alert'].sum()
    n_expiry = d['Expiry Alert'].sum()
    vol_total= d['Daily Volume (€)'].sum()

    kpis = [
        kpi_card('Total Products',         f'{n_total:,}',           SG_DARK),
        kpi_card('Near Barrier (<10%)',    f'{n_barrier}',            ORANGE),
        kpi_card('Expiring Soon (<30d)',   f'{n_expiry}',             YELLOW),
        kpi_card('Knocked Out',            f'{n_ko}',                 SG_RED),
        kpi_card('Daily Volume',           f'€{vol_total:,.0f}',      GREEN),
    ]

    # Chart 1 — donut by type
    type_counts = d['Type'].value_counts()
    fig_type = go.Figure(go.Pie(
        labels=type_counts.index, values=type_counts.values,
        hole=.5, marker_colors=px.colors.qualitative.Set2,
        textinfo='percent', hoverinfo='label+value'
    ))
    fig_type.update_layout(
        title=dict(text='Products by Type', font=dict(size=13)),
        margin=dict(t=40,b=10,l=10,r=10), height=280,
        showlegend=True, legend=dict(font=dict(size=10)),
        paper_bgcolor='white', plot_bgcolor='white'
    )

    # Chart 2 — barrier proximity scatter
    d_active = d[d['Status'] == 'Active'].copy()
    fig_bar = go.Figure()
    colors_map = {'Turbo Call':SG_RED,'Turbo Put':'#003087','Bonus Certificate':GREEN,
                  'Discount Certificate':ORANGE,'Reverse Convertible':'#9B59B6',
                  'Warrant Call':'#E67E22','Warrant Put':'#1ABC9C'}
    for ptype in d_active['Type'].unique():
        sub = d_active[d_active['Type']==ptype]
        fig_bar.add_trace(go.Scatter(
            x=sub['Days to Expiry'], y=sub['Barrier Proximity (%)'],
            mode='markers', name=ptype,
            marker=dict(color=colors_map.get(ptype,'gray'), size=7, opacity=0.7),
            hovertemplate='<b>%{customdata[0]}</b><br>Underlying: %{customdata[1]}<br>'
                          'Barrier Proximity: %{y:.1f}%<br>Days to Expiry: %{x}<extra></extra>',
            customdata=sub[['Product ID','Underlying']].values
        ))
    # Alert zones
    fig_bar.add_hrect(y0=0, y1=BARRIER_ALERT_PCT, fillcolor='red', opacity=0.06, line_width=0)
    fig_bar.add_vrect(x0=0, x1=EXPIRY_ALERT_DAYS, fillcolor='orange', opacity=0.06, line_width=0)
    fig_bar.add_hline(y=BARRIER_ALERT_PCT, line_dash='dash', line_color=SG_RED, line_width=1,
                      annotation_text='Barrier Alert Zone', annotation_position='top right',
                      annotation_font=dict(size=10, color=SG_RED))
    fig_bar.update_layout(
        title=dict(text='Barrier Proximity vs Days to Expiry', font=dict(size=13)),
        xaxis_title='Days to Expiry', yaxis_title='Distance to Barrier (%)',
        height=280, margin=dict(t=40,b=40,l=50,r=20),
        paper_bgcolor='white', plot_bgcolor='white',
        legend=dict(font=dict(size=10))
    )
    fig_bar.update_xaxes(showgrid=True, gridcolor='#f0f0f0')
    fig_bar.update_yaxes(showgrid=True, gridcolor='#f0f0f0')

    # Table
    display_cols = ['Product ID','Type','Underlying','Spot (Current)','Barrier',
                    'Barrier Proximity (%)','Days to Expiry','Daily Volume (€)','Status']
    d_display = d[display_cols].sort_values('Barrier Proximity (%)')

    def status_badge(status):
        colors = {'Knocked Out': SG_RED, 'Active': GREEN}
        return status

    table = dash_table.DataTable(
        data=d_display.to_dict('records'),
        columns=[{'name':c,'id':c} for c in display_cols],
        page_size=12,
        sort_action='native',
        filter_action='native',
        style_table={'overflowX':'auto'},
        style_header={
            'backgroundColor':SG_DARK,'color':'white',
            'fontWeight':'600','fontSize':'12px','textAlign':'left',
            'border':'none','padding':'10px 12px'
        },
        style_cell={
            'fontSize':'12px','padding':'8px 12px',
            'textAlign':'left','border':'1px solid #f0f0f0',
            'fontFamily':'Helvetica, Arial'
        },
        style_data_conditional=[
            {'if':{'filter_query':'{Status} = "Knocked Out"'},
             'backgroundColor':'#fff0f0','color':SG_RED,'fontWeight':'600'},
            {'if':{'filter_query':'{Barrier Proximity (%)} < 10 && {Status} = "Active"'},
             'backgroundColor':'#fff8e1','color':ORANGE,'fontWeight':'600'},
            {'if':{'filter_query':f'{{Days to Expiry}} <= {EXPIRY_ALERT_DAYS} && {{Status}} = "Active"'},
             'backgroundColor':'#fffde7'},
            {'if':{'row_index':'odd'},'backgroundColor':'#fafafa'},
        ],
        style_filter={'fontSize':'11px'},
    )

    return kpis, fig_type, fig_bar, table

# ─────────────────────────────────────────
# 6. RUN
# ─────────────────────────────────────────
if __name__ == '__main__':
    print("\n✅ SG Zertifikate Product Tracker — starting...")
    print("   Open your browser at: http://127.0.0.1:8050\n")
    app.run(debug=False, port=8050)
