import json


def canonical(data):
    ordered = [[item['period'],item['seal']] for item in data['items']]
    return json.dumps([data['schedule'],data['revision'],ordered],ensure_ascii=False,separators=(',',':'))
