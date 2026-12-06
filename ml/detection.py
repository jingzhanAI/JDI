from statistics import mean, stdev

def historical_z(value, history):
    if len(history) < 6:
        return None
    sd = stdev(history)
    return (value - mean(history)) / sd if sd else None
