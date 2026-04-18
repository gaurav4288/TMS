import redis
import json
from django.conf import settings

redis_client = redis.from_url(settings.REDIS_URL, decode_responses=True)


def publish_event(job_id, data):
    channel = f"tender_progress:{job_id}"
    print("REDIS PUBLISH:", channel, data)
    redis_client.publish(channel, json.dumps(data))
