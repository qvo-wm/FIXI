from datetime import datetime, timedelta

_FIXED_UNITS = (
    ("seconds", ("second", "seconds"), 1),
    ("minutes", ("minute", "minutes"), 60),
    ("hours", ("hour", "hours"), 3600),
    ("days", ("day", "days"), 86400),
    ("weeks", ("week", "weeks"), 604800),
)

class Date:
    def __init__(self, date_input):
        formats = [
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%d %H:%M:%S.%f %z %Z",
            "%Y-%m-%dT%H:%M:%S%z",
            "%Y-%m-%dT%H:%M:%SZ",
            "%Y-%m-%dT%H:%M:%S",
            "%Y-%m-%dT%H:%M:%S.%f", 
        ]
        
        self.date = None
        for format in formats:
            try:
                self.date = datetime.strptime(date_input, format)
                break
            except ValueError:
                continue
        
        if self.date is None:
            raise ValueError(f"unable to parse date: {date_input}")

    def strftime(self, layout):
        layout = layout.replace("yyyy", "%Y")
        layout = layout.replace("MM", "%m")
        layout = layout.replace("dd", "%d")
        layout = layout.replace("hh", "%H")
        layout = layout.replace("mm", "%M")
        layout = layout.replace("ss", "%S")
        layout = layout.replace("a", "%p")
        layout = layout.replace("EEEE", "%A")
        layout = layout.replace("E", "%a")
        return self.date.strftime(layout)
    
    def timestamp(self):
        return int(self.date.timestamp())
    
    def sub(self, unit, amount):
        for name, aliases, _ in _FIXED_UNITS:
            if unit in aliases:
                return Date((self.date - timedelta(**{name: amount})).isoformat())
        if unit in ["month", "months"]:
            return Date((self.date.replace(month=self.date.month - amount)).isoformat())
        if unit in ["year", "years"]:
            return Date((self.date.replace(year=self.date.year - amount)).isoformat())
    
    def add(self, unit, amount):
        for name, aliases, _ in _FIXED_UNITS:
            if unit in aliases:
                return Date((self.date + timedelta(**{name: amount})).isoformat())
        if unit in ["month", "months"]:
            new_month = self.date.month + amount
            new_year = self.date.year + (new_month - 1) // 12
            new_month = (new_month - 1) % 12 + 1
            if self.date.day > 28:
                if new_month == 2:
                    new_day = min(self.date.day, 29)
                    if new_day == 29 and not (new_year % 4 == 0 and (new_year % 100 != 0 or new_year % 400 == 0)):
                        new_day = 28
                else:
                    new_day = min(self.date.day, [31, 30][new_month % 2])
            else:
                new_day = self.date.day
                
            new_date = self.date.replace(year=new_year, month=new_month, day=new_day)
            return Date(new_date.isoformat())
        if unit in ["year", "years"]:
            return Date((self.date.replace(year=self.date.year + amount)).isoformat())
    
    def diff(self, unit, diff_date):
        for _, aliases, divisor in _FIXED_UNITS:
            if unit in aliases:
                seconds = (self.date - diff_date.date).total_seconds()
                return int(seconds if divisor == 1 else seconds / divisor)
        if unit in ["month", "months"]:
            return (self.date.year - diff_date.date.year) * 12 + (self.date.month - diff_date.date.month)
        if unit in ["year", "years"]:
            return self.date.year - diff_date.date.year
    
    def hour(self):
        return self.date.hour
    
    def minute(self):
        return self.date.minute
    
    def second(self):
        return self.date.second
    
    def month(self):
        return self.date.month
    
    def day_of_month(self):
        return self.date.day
    
    def day_of_week(self):
        weekday = self.date.weekday() + 1  # Monday is 0 in python, so
        return weekday % 7 or 7  # Convert to Sunday = 7
     
    def week_of_year(self):
        return self.date.isocalendar()[1]
    
    def year(self):
        return self.date.year
    
    def UTC(self):
        return self.date.strftime("%Y-%m-%d %H:%M:%S.%f %z %Z")
