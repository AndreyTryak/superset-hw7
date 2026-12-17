import json, os
from pathlib import Path
from flask import g
from superset.app import create_app

ROOT=Path(os.environ['SUPERSET_HOME'])
def metric(label,expr):
    return dict(expressionType='SQL',sqlExpression=expr,label=label,
                hasCustomLabel=True,optionName='metric_'+str(list(expr.encode())[-3:]))
rides=metric('Поездки','SUM(trips)')
usd=metric('Сумма, $','SUM(cents) / 100.0')
avg=metric('Средняя дистанция','SUM(miles) / SUM(trips)')
defs=[
 ('Поездки','big_number_total',4,17,dict(metric=rides,y_axis_format=',.0f')),
 ('Сумма поездок, USD','big_number_total',4,17,dict(metric=usd,y_axis_format=',.2f')),
 ('Средняя дистанция, мили','big_number_total',4,17,dict(metric=avg,y_axis_format='.2f')),
 ('Поездки по часу посадки','echarts_timeseries_bar',8,35,
  dict(x_axis='hour_label',metrics=[rides],groupby=[],x_axis_sort='name',
       x_axis_sort_asc=True,show_legend=False,y_axis_format=',.0f',truncateYAxis=False,
       x_axis_title='Час посадки',x_axis_title_margin=25,show_value=False)),
 ('Доля поездок по поставщикам','pie',4,35,
  dict(groupby=['vendor'],metric=rides,donut=True,show_legend=True,show_labels=True,
       label_type='key_percent',labels_outside=True,outerRadius=76,innerRadius=45,
       number_format=',.0f',percent_format='.1%',sort_by_metric=True)),
 ('Сумма поездок по районам, USD','echarts_timeseries_bar',6,51,
  dict(x_axis='borough',metrics=[usd],groupby=[],orientation='horizontal',
       x_axis_sort='sum',x_axis_sort_asc=True,show_legend=False,
       y_axis_format=',.0f',show_value=True,truncateYAxis=False,y_axis_bounds=[0,2500000])),
 ('Топ-10 зон посадки','table',6,51,
  dict(groupby=['zone_name','borough','zone_id'],metrics=[rides],query_mode='aggregate',
       order_by_cols=[],order_desc=True,timeseries_limit_metric=rides,row_limit=10,
       show_cell_bars=True,include_search=False,table_timestamp_format='smart_date',
       column_config={'Поездки':{'d3NumberFormat':',.0f','showCellBars':True}}))]
app=create_app()
with app.app_context():
    from superset import db,security_manager as sm
    from superset.models.core import Database
    from superset.models.dashboard import Dashboard
    from superset.models.slice import Slice
    from superset.connectors.sqla.models import SqlaTable
    session=db.session
    admin=sm.find_user(username='user22')
    if not admin:
        admin=sm.add_user('user22','Andrey','Tryakin','user22@localhost.localdomain',
                          sm.find_role('Admin'),(ROOT/'password').read_text().strip())
    if not admin:
        raise RuntimeError('Superset account creation failed')
    g.user=admin
    def upsert(model,**where):
        obj=session.query(model).filter_by(**where).one_or_none()
        if obj is None:
            obj=model(**where)
            session.add(obj)
        return obj
    uri='sqlite:///'+str(ROOT/'taxi.db')
    engine=upsert(Database,sqlalchemy_uri=uri)
    engine.database_name='HW7 Cloudberry snapshot'
    engine.set_sqlalchemy_uri(uri)
    engine.expose_in_sqllab=False
    session.flush()
    table=upsert(SqlaTable,database_id=engine.id,table_name='trips')
    table.database=engine
    table.owners=[admin]
    session.flush()
    table.fetch_metadata()
    labels=dict(zone_name='Зона',borough='Район',zone_id='ID',vendor='Поставщик',hour_label='Час')
    for col in table.columns:
        if col.column_name in labels:
            col.verbose_name=labels[col.column_name]
    session.flush()
    dashboard=upsert(Dashboard,slug='user22-nyc-taxi')
    dashboard.dashboard_title='user22'
    dashboard.owners=[admin]
    dashboard.published=True
    filters=[dict(id='NATIVE_FILTER-'+col,name=label,filterType='filter_select',
                  type='NATIVE_FILTER',targets=[dict(datasetId=table.id,column={'name':col})],
                  controlValues=dict(multiSelect=True,enableEmptyFilter=False,inverseSelection=False),
                  defaultDataMask=dict(extraFormData={},filterState={},ownState={}),
                  cascadeParentIds=[],scope=dict(rootPath=['ROOT_ID'],excluded=[]))
             for col,label in [('borough','Район посадки'),('vendor','Поставщик')]]
    dashboard.json_metadata=json.dumps(dict(color_scheme='supersetColors',cross_filters_enabled=True,
                                        native_filter_configuration=filters,refresh_frequency=0))
    session.flush()
    layout={'DASHBOARD_VERSION_KEY':'v2',
      'ROOT_ID':dict(type='ROOT',id='ROOT_ID',children=['GRID_ID']),
      'GRID_ID':dict(type='GRID',id='GRID_ID',parents=['ROOT_ID'],children=[]),
      'HEADER_ID':dict(type='HEADER',id='HEADER_ID',meta={'text':'user22'})}
    layout['GRID_ID']['children'].append('ROW-title')
    layout['ROW-title']=dict(id='ROW-title',type='ROW',parents=['ROOT_ID','GRID_ID'],
        children=['MARKDOWN-intro'],meta={'background':'BACKGROUND_TRANSPARENT'})
    layout['MARKDOWN-intro']=dict(id='MARKDOWN-intro',type='MARKDOWN',children=[],
        parents=['ROOT_ID','GRID_ID','ROW-title'],meta=dict(width=12,height=8,
        code='### Такси Нью-Йорка (Cloudberry, HW6). В выборку входят 13 поездок вне января 2024 года'))
    charts=[]
    for i,(name,kind,width,height,options) in enumerate(defs):
        chart=upsert(Slice,slice_name=name,datasource_id=table.id,datasource_type='table')
        chart.viz_type=kind
        chart.owners=[admin]
        session.flush()
        form=dict(datasource=f'{table.id}__table',viz_type=kind,slice_id=chart.id,
                  dashboards=[dashboard.id],adhoc_filters=[],time_range='No filter',
                  row_limit=1000,color_scheme='supersetColors',emit_filter=True)
        form.update(options)
        chart.params=json.dumps(form,ensure_ascii=False)
        chart.query_context=None
        charts.append(chart)
        if i in (0,3,5):
            row=f'ROW-{i}'
            layout['GRID_ID']['children'].append(row)
            layout[row]=dict(id=row,type='ROW',parents=['ROOT_ID','GRID_ID'],
                             children=[],meta={'background':'BACKGROUND_TRANSPARENT'})
        key=f'CHART-{chart.id}'
        layout[row]['children'].append(key)
        layout[key]=dict(type='CHART',id=key,children=[],parents=['ROOT_ID','GRID_ID',row],
                         meta=dict(chartId=chart.id,uuid=str(chart.uuid),sliceName=name,width=width,height=height))
    dashboard.slices=charts
    dashboard.position_json=json.dumps(layout,ensure_ascii=False)
    session.commit()
    ids=dict(dashboard=dashboard.id,charts=[c.id for c in charts],dataset=table.id)
    previous=ROOT/'ids.json'
    if previous.exists() and json.loads(previous.read_text())!=ids:
        raise RuntimeError('Object IDs changed')
    previous.write_text(json.dumps(ids))
    print('Superset',ids)
