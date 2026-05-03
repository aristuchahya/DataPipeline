from datetime import datetime

class Metadata:
    def __init__(self):
        pass
    
    def generate(self, **kwargs):
        tags = kwargs.get('tags')
        path_data_raw = kwargs.get('path')
        content_type = kwargs.get('content_type')
        
        metadata = {
            "link" : kwargs.get('link'),
            "tags": tags if isinstance(tags, list) else [tags],
            "source": kwargs.get('source'),
            "title": kwargs.get('title'),
            "sub_title": None,
            "range_data": kwargs.get('range_data'),
            "create_date": int(datetime.now().timestamp()),
            "update_date": int(datetime.now().timestamp()),
            "description": kwargs.get('description'),
            "category": kwargs.get('category'),
            "sub_category": kwargs.get('sub_category'),
            "path_data" : kwargs.get('path_data'),
            "path": path_data_raw if isinstance(path_data_raw, list) else [path_data_raw],
            "crawling_time": int(datetime.now().timestamp()),
            "region": kwargs.get('region'),
            "level": kwargs.get('level'),
            "stage": "Crawling data",
            "schedule_interval": kwargs.get('schedule_interval'),
            "crawl_method" : kwargs.get('crawl_method'),
            "content_type" : content_type if isinstance(content_type, list) else [content_type],
            "file_size" : int(kwargs.get('file_size'))
            
        }
        
        return metadata
    