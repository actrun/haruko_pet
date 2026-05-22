# weather.py - 病娇风格（《爱之巢》晴小姐版）
import requests
import json
from datetime import datetime
import time
import random  # 添加这一行


class WeatherAPI:
    """天气API调用类"""
    
    def __init__(self):
        # 使用 wttr.in（免费，无需密钥）
        self.wttr_url = "https://wttr.in/{city}?format=j1"
        
        # 备用API
        self.amap_key = ""  # 高德API密钥（可选）
        self.amap_geo_url = "https://restapi.amap.com/v3/geocode/geo"
        self.amap_weather_url = "https://restapi.amap.com/v3/weather/weatherInfo"
        
        self.owm_key = ""  # OpenWeatherMap API密钥（可选）
        self.owm_url = "https://api.openweathermap.org/data/2.5/weather"
    
    def get_weather_wttr(self, city_name="beijing"):
        """使用wttr.in获取天气"""
        try:
            url = self.wttr_url.format(city=city_name)
            response = requests.get(url, timeout=10)
            data = response.json()
            
            current = data.get("current_condition", [{}])[0]
            location = data.get("nearest_area", [{}])[0]
            
            weather_map = {
                "Sunny": "☀️ 晴天", "Clear": "☀️ 晴朗", "Partly cloudy": "⛅ 多云",
                "Cloudy": "☁️ 阴天", "Overcast": "☁️ 阴天", "Mist": "🌫️ 雾天",
                "Fog": "🌫️ 雾天", "Light rain": "🌧️ 小雨", "Moderate rain": "🌧️ 中雨",
                "Heavy rain": "🌧️ 大雨", "Thunderstorm": "⛈️ 雷阵雨", "Snow": "❄️ 雪",
                "Light snow": "❄️ 小雪", "Patchy rain": "🌧️ 阵雨"
            }
            
            weather_desc = current.get("weatherDesc", [{}])[0].get("value", "未知")
            for en, zh in weather_map.items():
                if en.lower() in weather_desc.lower():
                    weather_desc = zh
                    break
            
            city_name_display = location.get("areaName", [{}])[0].get("value", city_name)
            
            return {
                "city": city_name_display,
                "weather": weather_desc,
                "temp": current.get("temp_C", "?"),
                "feels_like": current.get("FeelsLikeC", "?"),
                "wind": current.get("winddir16Point", "?"),
                "wind_speed": current.get("windspeedKmph", "?"),
                "humidity": current.get("humidity", "?"),
                "uv_index": current.get("uvIndex", "?"),
                "pressure": current.get("pressure", "?"),
                "visibility": current.get("visibility", "?"),
                "report_time": current.get("observation_time", "")
            }
        except Exception as e:
            print(f"天气获取失败: {e}")
            return None
    
    def get_weather_simple(self, city_name="北京"):
        """备用天气API"""
        try:
            url = f"https://api.66mz8.com/api/weather.php?format=json&city={city_name}"
            response = requests.get(url, timeout=10)
            data = response.json()
            
            if data.get("code") == 200:
                return {
                    "city": data.get("city", city_name),
                    "weather": data.get("weather", "?"),
                    "temp": data.get("temp", "?"),
                    "humidity": data.get("humidity", "?"),
                    "wind": data.get("wind", "?"),
                    "report_time": datetime.now().strftime("%Y-%m-%d %H:%M")
                }
        except Exception as e:
            print(f"备用天气API失败: {e}")
        return None


class WeatherWidget:
    """天气小部件 - 病娇版"""
    
    def __init__(self, parent):
        self.parent = parent
        self.weather_api = WeatherAPI()
        self.current_city = "北京"
        self.cache_weather = None
        self.cache_time = None
        self.last_check_hour = -1
    
    def get_weather_info(self, city_name=None):
        """获取天气信息（带缓存，5分钟内不重复请求）"""
        if city_name:
            self.current_city = city_name
        
        current_time = time.time()
        if self.cache_weather and self.cache_time and (current_time - self.cache_time) < 300:
            return self.cache_weather
        
        weather = self.weather_api.get_weather_wttr(self.current_city)
        
        if not weather:
            weather = self.weather_api.get_weather_simple(self.current_city)
        
        if weather:
            self.cache_weather = weather
            self.cache_time = current_time
        
        return weather
    
    def format_weather_message(self, weather):
        """格式化天气消息 - 病娇版"""
        if not weather:
            return "主人...天气信息获取失败了...不过没关系，反正主人也出不去~"
        
        # 获取温度
        temp = "?"
        try:
            temp = int(float(weather['temp']))
        except:
            pass
        
        # 病娇版天气播报
        msg = f"🔒 {weather['city']}的天气...和主人的处境一样呢~\n"
        msg += f"☁️ 天气：{weather['weather']}\n"
        msg += f"🌡️ 温度：{weather['temp']}°C"
        
        if 'feels_like' in weather and weather['feels_like']:
            msg += f"（体感{weather['feels_like']}°C）"
        msg += "\n"
        
        if 'humidity' in weather and weather['humidity']:
            msg += f"💧 湿度：{weather['humidity']}%\n"
        
        if 'wind' in weather and weather['wind']:
            msg += f"💨 风向：{weather['wind']}\n"
        
        # 病娇式温馨提示
        if temp != "?":
            if temp <= 0:
                msg += "🧣 外面很冷呢...还好主人不用出去，待在晴身边最暖和~"
            elif temp <= 10:
                msg += "🧥 外面有点冷...主人还是乖乖待在晴这里比较好~"
            elif temp >= 30:
                msg += "🥵 外面好热呢...主人出去会中暑的...还是留下来陪晴吧~"
            elif temp >= 35:
                msg += "🥵 太热了！主人哪里都不要去...晴会照顾你的~"
            else:
                msg += "🌸 今天的天气很适合和晴一起被关着呢...开个玩笑~"
        
        return msg
    
    def check_weather_periodically(self):
        """定时检查天气（早上8点播报）"""
        current_hour = datetime.now().hour
        
        # 早上8点播报（病娇叫你起床）
        if current_hour == 8 and self.last_check_hour != 8:
            self.last_check_hour = 8
            weather = self.get_weather_info()
            if weather:
                msg = self.format_weather_message(weather)
                if hasattr(self.parent, 'show_dialog'):
                    self.parent.show_dialog(msg, 8000)
        
        elif current_hour not in [8]:
            self.last_check_hour = -1
    
    def show_weather_command(self, city_name=None):
        """手动查看天气命令 - 病娇版"""
        weather = self.get_weather_info(city_name)
        
        if weather:
            msg = self.format_weather_message(weather)
        else:
            msg = "主人...天气信息获取失败了...不过外面的世界对主人来说不重要吧~"
        
        if hasattr(self.parent, 'show_dialog'):
            self.parent.show_dialog(msg, 6000)
        
        return msg