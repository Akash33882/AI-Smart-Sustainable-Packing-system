from datetime import datetime,timezone
from time import monotonic
from threading import Lock
import httpx
from ..schemas import WeatherResponse

class WeatherService:
    def __init__(self,key): self.key=key; self.cache={}; self.lock=Lock()
    def get(self,city):
        key=city.casefold().strip()
        with self.lock:
            cached=self.cache.get(key)
            if cached and monotonic()-cached[0]<600: return {**cached[1],'cached':True}
        if not self.key: return self.unavailable(city,'Weather API key not configured. Enter storage conditions manually.')
        try:
            r=httpx.get('https://api.openweathermap.org/data/2.5/weather',params={'q':city,'appid':self.key,'units':'metric'},timeout=4.0)
            r.raise_for_status(); d=r.json()
            result=WeatherResponse(status='success',location=d['name']+', '+d['sys']['country'],temperature_c=d['main']['temp'],humidity_pct=d['main']['humidity'],timestamp=datetime.fromtimestamp(d['dt'],timezone.utc).isoformat(),source='OpenWeather Current Weather',cached=False,warnings=['Outdoor conditions are not verified storage conditions. Confirm manually.']).model_dump(mode='json')
            with self.lock:
                if len(self.cache)>=100: self.cache.pop(next(iter(self.cache)))
                self.cache[key]=(monotonic(),result)
            return result
        except Exception: return self.unavailable(city,'Weather service unavailable. Enter conditions manually.')
    @staticmethod
    def unavailable(city,warning): return {'status':'unavailable','location':city,'temperature_c':None,'humidity_pct':None,'timestamp':None,'source':None,'cached':False,'warnings':[warning]}
