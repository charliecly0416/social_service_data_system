import urllib.parse
from math import radians, sin, cos, asin, sqrt

import numpy as np
import pandas as pd
from flask import Flask, render_template, request, redirect

from config import Config
from database import call_db, CRUD_db
from location import gd_map, gd_address, gd_route
from map import create_map

app = Flask(__name__)
app.secret_key = Config.SECRET_KEY

# Shanghai district list for validation
SH_DISTRICTS = [
    '黄浦区', '徐汇区', '长宁区', '静安区', '普陀区', '虹口区', '杨浦区', '闵行区',
    '宝山区', '嘉定区', '浦东新区', '金山区', '松江区', '青浦区', '奉贤区', '崇明区',
]


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _static_map_url(items):
    """Build an Amap static-map URL showing a single marker with label."""
    lon, lat = items[2].split(',')
    label_lat = str(float(lat) + 0.0004)
    return (
        f'https://restapi.amap.com/v3/staticmap?'
        f'markers=mid,0x0000FF,A:{items[2]}'
        f'&zoom=16&size=1024*768'
        f'&labels={items[3]},2,0,16,0xFFFFFF,0x008000:{lon},{label_lat}'
        f'&key={Config.AMAP_KEY}'
    )


def _road_map_url(coord_str):
    """Build an Amap static-map URL for a driving route polyline."""
    return (
        f'https://restapi.amap.com/v3/staticmap?'
        f'&size=1024*768&paths=10,0x0000ff,1,,:{coord_str}'
        f'&key={Config.AMAP_KEY}'
    )


def _navigate_url(start, end):
    """Build an Amap web navigation URL."""
    url = (
        f'https://www.amap.com/dir?'
        f'from[name]={start[0]}&from[lnglat]={start[1]}'
        f'&to[name]={end[0]}&to[lnglat]={end[1]}'
        f'&type=car&policy=1'
    )
    return urllib.parse.quote(url, safe='=/:&?')


def _haversine(lat_a, lat_b, lon_a, lon_b):
    """Calculate the great-circle distance (km) between two points."""
    lon_a, lon_b, lat_a, lat_b = map(radians, [lon_a, lon_b, lat_a, lat_b])
    d_lat = lat_b - lat_a
    d_lon = lon_b - lon_a
    a = sin(d_lat / 2) ** 2 + cos(lat_a) * cos(lat_b) * sin(d_lon / 2) ** 2
    return round(2 * asin(sqrt(a)) * 6371, 2)


def _deduplicate_and_sort(lon_n, lat_n, datalist, columns, subset, sort_by):
    """Append distance column, deduplicate, and sort a datalist."""
    for item in datalist:
        lon = float(item[2].split(',')[0])
        lat = float(item[2].split(',')[1])
        item.append(_haversine(lat_n, lat, lon_n, lon))
    df = pd.DataFrame(datalist, columns=columns)
    df = df.drop_duplicates(subset=subset).sort_values(by=sort_by)
    return df.values.tolist()


# ---------------------------------------------------------------------------
# Routes - public pages
# ---------------------------------------------------------------------------

@app.route('/')
def index():
    len_re = len(call_db('select * from 居住证网点地址信息'))
    len_so = len(call_db('select * from 社保卡网点地址信息'))
    len_de = len(call_db('select * from 开发者信息', if_order=False))
    return render_template('index.html', len_re=len_re, len_so=len_so, len_de=len_de)


@app.route('/index')
def home():
    return index()


# ---------------------------------------------------------------------------
# Routes - service point pages
# ---------------------------------------------------------------------------

@app.route('/residence')
def residence():
    datalist = call_db('select * from 居住证网点地址信息')
    markers = []
    for item in datalist:
        markers.append({
            'location': [float(i) for i in item[2].split(',')[::-1]],
            'popup': item[3],
        })
        item.append(_static_map_url(item))
    create_map(markers, 'templates/residence_map.html')
    return render_template('residence.html', datalist=datalist)


@app.route('/residence_map')
def residence_map():
    return render_template('residence_map.html')


@app.route('/society')
def society():
    datalist = call_db('select * from 社保卡网点地址信息')
    markers = []
    for item in datalist:
        markers.append({
            'location': [float(i) for i in item[2].split(',')[::-1]],
            'popup': item[3],
        })
        item.append(_static_map_url(item))
    create_map(markers, 'templates/society_map.html')
    return render_template('society.html', datalist=datalist)


@app.route('/society_map')
def society_map():
    return render_template('society_map.html')


# ---------------------------------------------------------------------------
# Routes - query system
# ---------------------------------------------------------------------------

@app.route('/query_system')
def query_system():
    return render_template('query_system.html')


@app.route('/query_system/info', methods=['POST', 'GET'])
def query_system_info():
    name = request.form.get('name')
    re_or_so = request.form.get('re_or_so')
    if name is None or re_or_so is None:
        return render_template('query_system/info.html', msg='匹配失败')
    name = name.strip()
    if len(name) == 0:
        return render_template('query_system/info.html', msg='匹配失败')

    table = '居住证网点地址信息' if re_or_so == '1' else '社保卡网点地址信息'
    datalist = call_db(
        f"select * from {table} where 联系地址 like '%{name}%' "
        f"or 区县街道 like '%{name}%' or 区县 like '%{name}%'"
    )
    if len(datalist) == 0:
        return render_template('query_system/info.html', msg='匹配失败')

    df = pd.DataFrame(datalist, columns=['区县', '联系地址', '经纬度', '区县街道', '联系电话'])
    df = df.drop_duplicates(subset=['区县', '联系地址', '经纬度'])
    datalist = df.values.tolist()
    for item in datalist:
        item.append(_static_map_url(item))
    return render_template('query_system/info_response.html', datalist=datalist)


@app.route('/query_system/info_response')
def query_system_info_response(datalist=None):
    return render_template('query_system/info_response.html', datalist=datalist)


@app.route('/query_system/near', methods=['POST', 'GET'])
def query_system_near():
    name = request.form.get('name')
    re_or_so = request.form.get('re_or_so')
    if name is None or re_or_so is None:
        return render_template('query_system/near.html', msg='匹配失败')
    name = name.strip()
    if len(name) == 0:
        return render_template('query_system/near.html', msg='匹配失败')

    table = '居住证网点地址信息' if re_or_so == '1' else '社保卡网点地址信息'
    datalist = call_db(f"select * from {table}")
    lo_la = gd_map(name)
    if lo_la is None:
        return render_template('query_system/near.html', msg='匹配失败')

    lon_n = float(lo_la.split(',')[0])
    lat_n = float(lo_la.split(',')[1])
    datalist = _deduplicate_and_sort(
        lon_n, lat_n, datalist,
        ['区县', '联系地址', '经纬度', '区县街道', '联系电话', '距离'],
        ['区县', '联系地址', '经纬度'], '距离',
    )
    for item in datalist:
        item.append(_static_map_url(item))
    return render_template('query_system/near_response.html', datalist=datalist)


@app.route('/query_system/near_response')
def query_system_near_response(datalist=None):
    return render_template('query_system/near_response.html', datalist=datalist)


@app.route('/query_system/road', methods=['POST', 'GET'])
def query_system_road():
    start = request.form.get('start')
    end = request.form.get('end')
    re_or_so = request.form.get('re_or_so')
    if start is None or re_or_so is None:
        return render_template('query_system/road.html', msg='匹配失败')
    start = start.strip()
    if len(start) == 0:
        return render_template('query_system/road.html', msg='匹配失败')

    table = '居住证网点地址信息' if re_or_so == '1' else '社保卡网点地址信息'
    datalist = call_db(f"select * from {table}")

    lo_la_st = gd_map(start)
    name_st = gd_address(start)
    if lo_la_st is None:
        return render_template('query_system/road.html', msg='匹配失败')

    lon_st = float(lo_la_st.split(',')[0])
    lat_st = float(lo_la_st.split(',')[1])

    if end is None or len(end.strip()) == 0:
        datalist = _deduplicate_and_sort(
            lon_st, lat_st, datalist,
            ['区县', '联系地址', '经纬度', '区县街道', '联系电话', '距离'],
            ['区县', '联系地址', '经纬度'], '距离',
        )
        lo_la_en = datalist[0][2]
        name_en = datalist[0][1]
    else:
        lo_la_en = gd_map(end)
        if lo_la_en is None:
            return render_template('query_system/road.html', msg='匹配失败')
        lon_en = float(lo_la_en.split(',')[0])
        lat_en = float(lo_la_en.split(',')[1])
        datalist = _deduplicate_and_sort(
            lon_en, lat_en, datalist,
            ['区县', '联系地址', '经纬度', '区县街道', '联系电话', '距离'],
            ['区县', '联系地址', '经纬度'], '距离',
        )
        lo_la_en = datalist[0][2]
        name_en = datalist[0][1]

    route = gd_route(lo_la_st, lo_la_en, 2)
    road = []
    latlon = []
    for i, step in enumerate(route):
        latlon.append(step['polyline'])
        road.append(f'步骤 {i + 1}: {step["instruction"]}')

    coord = ';'.join(latlon)
    web = _road_map_url(coord)
    navi = _navigate_url([name_st, lo_la_st], [name_en, lo_la_en])
    return render_template(
        'query_system/road_response.html',
        road=road, web=web, step=len(road), navi=navi,
    )


@app.route('/query_system/road_response')
def query_system_road_response(road=None, web=None, step=None, navi=None):
    return render_template(
        'query_system/road_response.html',
        road=road, web=web, step=step, navi=navi,
    )


# ---------------------------------------------------------------------------
# Routes - developer tools (login / CRUD)
# ---------------------------------------------------------------------------

@app.route('/login', methods=['POST', 'GET'])
def login():
    name = request.form.get('name')
    passw = request.form.get('passw')
    if name is not None and passw is not None:
        name = name.strip()
        passw = passw.strip()
        devs = call_db('select * from 开发者信息', if_order=False)
        if any(item[0] == name and item[1] == passw for item in devs):
            return developer_tools()
        return render_template('login.html', msg='用户名或密码错误')
    return render_template('login.html', msg='缺少用户名或密码')


@app.route('/developer_tools')
def developer_tools():
    return render_template('developer_tools.html')


@app.route('/developer_tools/signin', methods=['POST', 'GET'])
def developer_tools_signin():
    name = request.form.get('name')
    passw = request.form.get('passw')
    passw_ag = request.form.get('passw_ag')
    if name is not None and passw is not None and passw_ag is not None:
        name = name.strip()
        passw = passw.strip()
        passw_ag = passw_ag.strip()
        dev_names = call_db('select 用户名 from 开发者信息', if_order=False)
        if any(item[0] == name for item in dev_names):
            return render_template('developer_tools/signin.html', msg='用户名已存在')
        if passw == passw_ag:
            CRUD_db(f'insert into 开发者信息(用户名,密码) values ("{name}","{passw}")')
            return redirect('/developer_tools')
        return render_template('developer_tools/signin.html', msg='两次输入密码不相同')
    return render_template('developer_tools/signin.html', msg='缺少用户名或密码')


@app.route('/developer_tools/create', methods=['POST', 'GET'])
def developer_tools_create():
    re_or_so = request.form.get('re_or_so')
    district = request.form.get('district')
    street = request.form.get('street')
    location = request.form.get('location')
    number = request.form.get('number')
    if not all([re_or_so, district, street, location, number]):
        return render_template('developer_tools/create.html', msg='缺少信息')

    district = district.strip()
    street = street.strip()
    location = location.strip()
    number = number.strip()

    if district not in SH_DISTRICTS:
        return render_template('developer_tools/create.html', msg='区县错误')
    if not street.endswith('受理点'):
        return render_template('developer_tools/create.html', msg='名称错误')

    coord = gd_map(location)
    if coord is None or len(location) == 0:
        return render_template('developer_tools/create.html', msg='地址错误')

    location = gd_address(location)
    data = [district, location, coord, street, number]
    data.append(_static_map_url(data))

    table = '居住证网点地址信息' if re_or_so == '1' else '社保卡网点地址信息'
    CRUD_db(
        f'insert into {table}(区县,联系地址,经纬度,区县街道,联系电话) '
        f'values ("{district}","{location}","{coord}","{street}","{number}")'
    )
    return render_template('developer_tools/create_response.html', data=data)


@app.route('/developer_tools/create_response')
def developer_tools_create_response(data=None):
    return render_template('developer_tools/create_response.html', data=data)


@app.route('/developer_tools/delete', methods=['POST', 'GET'])
def developer_tools_delete():
    re_or_so = request.form.get('re_or_so')
    name = request.form.get('name')
    if re_or_so is None or name is None:
        return render_template('developer_tools/delete.html', msg='缺少信息')

    name = name.strip()
    table = '居住证网点地址信息' if re_or_so == '1' else '社保卡网点地址信息'
    datalist = call_db(
        f"select * from {table} where 联系地址 like '%{name}%' or 区县街道 like '%{name}%'"
    )
    if len(datalist) == 0:
        return render_template('developer_tools/delete.html', msg='无匹配信息')
    if len(datalist) > 1:
        return render_template('developer_tools/delete.html', msg='匹配到多条信息')

    data = datalist[0]
    data.append(_static_map_url(data))
    CRUD_db(f'delete from {table} where 联系地址="{data[1]}" and 区县街道="{data[3]}"')
    return render_template('developer_tools/delete_response.html', data=data)


@app.route('/developer_tools/delete_response')
def developer_tools_delete_response(data=None):
    return render_template('developer_tools/delete_response.html', data=data)


@app.route('/developer_tools/update', methods=['POST', 'GET'])
def developer_tools_update():
    re_or_so = request.form.get('re_or_so')
    name = request.form.get('name')
    district = request.form.get('district')
    street = request.form.get('street')
    location = request.form.get('location')
    number = request.form.get('number')

    if not (re_or_so and name and any([district, street, location, number])):
        return render_template('developer_tools/update.html', msg='缺少信息')

    name = name.strip()
    table = '居住证网点地址信息' if re_or_so == '1' else '社保卡网点地址信息'
    datalist = call_db(
        f"select * from {table} where 联系地址 like '%{name}%' or 区县街道 like '%{name}%'"
    )
    if len(datalist) == 0:
        return render_template('developer_tools/update.html', msg='无匹配信息')
    if len(datalist) > 1:
        return render_template('developer_tools/update.html', msg='匹配到多条信息')

    data = datalist[0]
    if district and district.strip() in SH_DISTRICTS:
        data[0] = district.strip()
    if street and street.strip().endswith('受理点'):
        data[3] = street.strip()
    if location and len(location.strip()) > 0 and gd_map(location.strip()):
        data[1] = gd_address(location.strip())
        data[2] = gd_map(gd_address(location.strip()))
    if number and len(number.strip()) > 0:
        data[4] = number.strip()

    data.append(_static_map_url(data))
    CRUD_db(
        f'update {table} set 区县="{data[0]}",联系地址="{data[1]}",'
        f'经纬度="{data[2]}",区县街道="{data[3]}",联系电话="{data[4]}" where'
        f' 联系地址 like "%{name}%" or 区县街道 like "%{name}%"'
    )
    return render_template('developer_tools/update_response.html', data=data)


@app.route('/developer_tools/update_response')
def developer_tools_update_response(data=None):
    return render_template('developer_tools/update_response.html', data=data)


@app.route('/developer_tools/read', methods=['POST', 'GET'])
def developer_tools_read():
    name = request.form.get('name')
    re_or_so = request.form.get('re_or_so')
    district = request.form.get('district')
    street = request.form.get('street')
    location = request.form.get('location')
    number = request.form.get('number')
    map_field = request.form.get('map')

    if name is None or re_or_so is None:
        return render_template('developer_tools/read.html', msg='缺失信息')
    if len(name.strip()) == 0:
        return render_template('developer_tools/read.html', msg='缺失信息')

    name = name.strip()
    table = '居住证网点地址信息' if re_or_so == '1' else '社保卡网点地址信息'
    raw = call_db(
        f"select * from {table} where 联系地址 like '%{name}%' "
        f"or 区县街道 like '%{name}%' or 区县 like '%{name}%'"
    )
    if len(raw) == 0:
        return render_template('developer_tools/read.html', msg='无匹配信息')

    datalist = []
    elements = ['区县', '区县街道网点', '联系地址', '联系电话', '网点地图']
    for item in raw:
        item.append(_static_map_url(item))
        datalist.append([item[0], item[3], item[1], item[4], item[5]])

    # Column visibility flags
    show = [
        district is None or district == '1',
        street is None or street == '1',
        location is None or location == '1',
        number is None or number == '1',
        map_field is None or map_field == '1',
    ]
    datalist = np.array(datalist)[:, show].tolist()
    elements = np.array(elements)[show].tolist()
    is_map = map_field is None or map_field == '1'
    return render_template(
        'developer_tools/read_response.html',
        datalist=datalist, elements=elements, is_map=is_map, width=len(elements),
    )


@app.route('/developer_tools/read_response')
def developer_tools_read_response(datalist=None, elements=None, is_map=None, width=None):
    return render_template(
        'developer_tools/read_response.html',
        datalist=datalist, elements=elements, is_map=is_map, width=width,
    )


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == '__main__':
    app.run(debug=False)
