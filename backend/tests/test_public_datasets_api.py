from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_public_datasets_total_and_first_page():
    response = client.get('/api/public-datasets?pageSize=10')
    assert response.status_code == 200
    data = response.json()
    assert data['total'] == 225
    assert data['page'] == 1
    assert len(data['items']) == 10
    assert data['items'][0]['id']
    assert data['items'][0]['stars']


def test_public_datasets_keyword_search():
    response = client.get('/api/public-datasets', params={'q': 'PeMS', 'pageSize': 5})
    assert response.status_code == 200
    data = response.json()
    assert data['total'] >= 1
    assert any('PeMS' in item['name'] for item in data['items'])


def test_public_datasets_business_filter():
    response = client.get('/api/public-datasets', params={'businessCategory': '运营', 'pageSize': 100})
    assert response.status_code == 200
    data = response.json()
    assert data['total'] == 137
    assert all(item['businessCategory'] == '运营' for item in data['items'])


def test_public_datasets_stats():
    response = client.get('/api/public-datasets/stats')
    assert response.status_code == 200
    data = response.json()
    assert data['total'] == 225
    business = {item['label']: item['value'] for item in data['businessDistribution']}
    assert business == {'运营': 137, '建设': 40, '养护': 35, '管理': 13}
    data_types = data['dataTypeDistribution']
    assert data_types[0]['value'] == 50
    assert data_types[0]['percentage'] == 22.2
    assert '/' in data_types[0]['label']
    assert data_types[1]['value'] == 33
    assert data_types[1]['percentage'] == 14.7
    assert sum(item['value'] for item in data['trafficScenarioDistribution']) == 509
    assert sum(item['value'] for item in data['taskTypeDistribution']) == 1240
    assert len(data['trafficScenarioDistribution']) > 8
    assert len(data['taskTypeDistribution']) > 8
    assert data['trafficScenarioDistribution'][0]['value'] == 109
    assert data['trafficScenarioDistribution'][0]['percentage'] == 48.4
    assert data['taskTypeDistribution'][0]['value'] == 90
    assert data['taskTypeDistribution'][0]['percentage'] == 40.0
    assert sum(item['value'] for item in data['overviewTrafficScenarioDistribution']) == 225
    assert sum(item['value'] for item in data['overviewTaskTypeDistribution']) == 225
    assert data['overviewTrafficScenarioDistribution'][0]['label'] == '城市道路/路口'
    assert data['overviewTrafficScenarioDistribution'][0]['value'] == 68
    assert data['overviewTrafficScenarioDistribution'][0]['percentage'] == 30.2
    assert data['overviewTaskTypeDistribution'][0]['label'] == '交通事件'
    assert data['overviewTaskTypeDistribution'][0]['value'] == 65
    assert data['overviewTaskTypeDistribution'][0]['percentage'] == 28.9
    assert 'businessCategory' in data['filterOptions']
    assert 'riskNote' not in data['filterOptions']
    assert data['filterOptions']['commercialUse'] == ['可商用', '不可商用', '未明确']
    assert '目标检测' in data['hotKeywords']


def test_public_dataset_detail():
    listing = client.get('/api/public-datasets?pageSize=1').json()
    dataset_id = listing['items'][0]['id']
    response = client.get(f'/api/public-datasets/{dataset_id}')
    assert response.status_code == 200
    data = response.json()
    assert data['id'] == dataset_id
    assert data['name']
    assert isinstance(data['tags'], list)


def test_public_dataset_template_download():
    response = client.get('/api/public-datasets/template')
    assert response.status_code == 200
    assert 'public_dataset_template.csv' in response.headers['content-disposition']
    template = response.content.decode('utf-8-sig')
    assert '数据集名称' in template
    assert '覆盖场景' in template
    assert '数据类型（如：文本、视觉、红外、雷达、交通流、气象、工程图纸等）' in template
    assert '可适配任务（如：交通流预测' in template
    assert '数据特点' in template
    assert '是否免费' in template
    assert '使用限制' in template
    assert '是否已下载' in template
    assert '适配项目' in template
    assert '备注' in template
    assert '官网链接' in template


def test_public_dataset_csv_import(monkeypatch, tmp_path):
    from app import public_datasets

    data_file = tmp_path / 'public_datasets.json'
    monkeypatch.setattr(public_datasets, 'DATA_FILE', data_file)
    public_datasets.load_public_datasets.cache_clear()
    csv_text = '数据集名称,一级类别,二级类别,数据模态,主要任务,典型场景,推荐等级,业务分类\n导入测试集,运营监测,目标检测,图像,目标检测,城市道路,高,运营\n'
    response = client.post(
        '/api/public-datasets/import',
        files={'file': ('public.csv', csv_text.encode('utf-8-sig'), 'text/csv')},
    )
    assert response.status_code == 200
    data = response.json()
    assert data['imported'] == 1
    assert data['stats']['total'] == 1
    listing = client.get('/api/public-datasets').json()
    assert listing['total'] == 1
    assert listing['items'][0]['name'] == '导入测试集'
    public_datasets.load_public_datasets.cache_clear()


def test_public_datasets_commercial_filter():
    response = client.get('/api/public-datasets', params={'commercialUse': '可商用', 'pageSize': 5})
    assert response.status_code == 200
    data = response.json()
    assert data['total'] > 0
    assert all(item['commercialUse'] == '可商用' for item in data['items'])


def test_public_dataset_commercial_license_keywords():
    from app.public_datasets import _infer_commercial

    assert _infer_commercial('CC BY 4.0', '') == '可商用'
    assert _infer_commercial('CC BY 4.5', '') == '可商用'
    assert _infer_commercial('Apache License 2.0', '') == '可商用'
    assert _infer_commercial('MIT License', '') == '可商用'
    assert _infer_commercial('CC BY-NC-ND 4.0', '') == '不可商用'
    assert _infer_commercial('非商业', '') == '不可商用'


def test_public_dataset_detail_contains_original_fields():
    response = client.get('/api/public-datasets/pub_0001')
    assert response.status_code == 200
    data = response.json()
    assert data['originalDataType']
    assert data['coverageScenario']
    assert data['adaptableTasks']


def test_public_datasets_traffic_scenario_options_are_split():
    response = client.get('/api/public-datasets/stats')
    assert response.status_code == 200
    options = response.json()['filterOptions']['trafficScenario']
    assert '高速公路' in options
    assert '城市道路/路口' in options
    assert '高速公路、城市道路/路口、车载/自动驾驶' not in options


def test_public_datasets_traffic_scenario_filter_matches_split_values():
    response = client.get('/api/public-datasets', params={'trafficScenario': '高速公路', 'pageSize': 100})
    assert response.status_code == 200
    data = response.json()
    assert data['total'] > 0
    assert all('高速公路' in item['trafficScenario'] for item in data['items'])


def test_public_datasets_recommendation_and_scale_filter_options_are_fixed():
    response = client.get('/api/public-datasets/stats')
    assert response.status_code == 200
    options = response.json()['filterOptions']
    assert options['recommendation'] == ['低', '中', '高']
    assert options['scaleLevel'] == ['小型', '中型', '大型', '未量化']


def test_public_datasets_recommendation_filter_uses_level():
    response = client.get('/api/public-datasets', params={'recommendation': '高', 'pageSize': 50})
    assert response.status_code == 200
    data = response.json()
    assert data['total'] > 0
    assert all(item['recommendationLevel'] == '高' for item in data['items'])


def test_public_dataset_import_round_trips_detail_fields(monkeypatch, tmp_path):
    from app import public_datasets

    data_file = tmp_path / 'public_datasets.json'
    monkeypatch.setattr(public_datasets, 'DATA_FILE', data_file)
    public_datasets.load_public_datasets.cache_clear()
    csv_text = (
        '数据集名称,数据类型（如：文本、视觉、红外、雷达、交通流、气象、工程图纸等）,数据特点,覆盖场景,'
        '可适配任务（如：交通流预测，事件检测/识别，时序定位，因果推理，多模态融合，图纸审核，路况感知，应急处置，路径规划，养护分析，其他）,'
        '是否免费,使用限制,是否已下载,适配项目,备注,官网链接,推荐等级,典型场景,数据规模\n'
        '导入完整集,视觉,覆盖白天夜间,城市路口,事件检测,免费,允许商用,否,项目A,备注A,https://example.org,高,城市道路/路口,10000 张图像\n'
    )
    response = client.post(
        '/api/public-datasets/import',
        files={'file': ('public.csv', csv_text.encode('utf-8-sig'), 'text/csv')},
    )
    assert response.status_code == 200
    detail = client.get('/api/public-datasets/pub_0001').json()
    assert detail['originalDataType'] == '视觉'
    assert detail['dataFeatures'] == '覆盖白天夜间'
    assert detail['coverageScenario'] == '城市路口'
    assert detail['adaptableTasks'] == '事件检测'
    assert detail['isFree'] == '免费'
    assert detail['usageRestriction'] == '允许商用'
    assert detail['isDownloaded'] == '否'
    assert detail['fitProject'] == '项目A'
    assert detail['remarks'] == '备注A'
    assert detail['links'][0]['url'] == 'https://example.org'
    public_datasets.load_public_datasets.cache_clear()
