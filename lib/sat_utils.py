### Helper functions
## Calculates the tx doppler frequency
import ephem
import math
import numpy as np
from datetime import datetime, timedelta, timezone
import time
C = 299792458.

def tx_dopplercalc(ephemdata, freq_at_sat, myloc):
    ephemdata.compute(myloc)
    doppler = round(freq_at_sat + ephemdata.range_velocity * freq_at_sat / C)
    return doppler
## Calculates the rx doppler frequency
def rx_dopplercalc(ephemdata, freq_at_sat, myloc):
    ephemdata.compute(myloc)
    doppler = round(freq_at_sat - ephemdata.range_velocity * freq_at_sat / C)
    return doppler

## Predictive tx doppler calculation - predicts future doppler based on rate
def tx_dopplercalc_predictive(ephemdata, freq_at_sat, myloc, prediction_seconds=0.25):
    ephemdata.compute(myloc)
    current_doppler = freq_at_sat + ephemdata.range_velocity * freq_at_sat / C
    
    # Adaptive prediction time based on doppler rate - addresses the core timing issue
    # Calculate initial rate to determine optimal prediction time
    temp_future = ephem.Date(myloc.date + 0.1 / 86400.0)  # 100ms test
    temp_loc = myloc.copy()
    temp_loc.date = temp_future
    ephemdata.compute(temp_loc)
    temp_doppler = freq_at_sat + ephemdata.range_velocity * freq_at_sat / C
    initial_rate = abs((temp_doppler - current_doppler) / 0.1)
    
    # Adaptive prediction time - key fix for northern latitude steep passes
    if initial_rate > 60:  # Very rapid change (steep passes, northern latitudes)
        prediction_seconds = 0.5  # 500ms - longer prediction for steep passes
    elif initial_rate > 30:   # Moderate rapid change
        prediction_seconds = 0.35  # 350ms
    elif initial_rate > 10:   # Normal rapid change
        prediction_seconds = 0.25  # 250ms (original)
    else:                      # Slow change
        prediction_seconds = 0.15  # 150ms
    
    # Calculate doppler rate using the adaptive prediction time
    future_time = ephem.Date(myloc.date + prediction_seconds / 86400.0)
    myloc_future = myloc.copy()
    myloc_future.date = future_time
    ephemdata.compute(myloc_future)
    future_doppler = freq_at_sat + ephemdata.range_velocity * freq_at_sat / C
    
    # Calculate rate and predict
    doppler_rate = (future_doppler - current_doppler) / prediction_seconds

    # Simplified prediction: the predicted doppler IS the future doppler
    predicted_doppler = future_doppler
    
    return round(predicted_doppler)

## Predictive rx doppler calculation - predicts future doppler based on rate  
def rx_dopplercalc_predictive(ephemdata, freq_at_sat, myloc, prediction_seconds=0.25):
    ephemdata.compute(myloc)
    current_doppler = freq_at_sat - ephemdata.range_velocity * freq_at_sat / C
    
    # Adaptive prediction time based on doppler rate - same logic as TX
    # Calculate initial rate to determine optimal prediction time
    temp_future = ephem.Date(myloc.date + 0.1 / 86400.0)  # 100ms test
    temp_loc = myloc.copy()
    temp_loc.date = temp_future
    ephemdata.compute(temp_loc)
    temp_doppler = freq_at_sat - ephemdata.range_velocity * freq_at_sat / C
    initial_rate = abs((temp_doppler - current_doppler) / 0.1)
    
    # Adaptive prediction time - key fix for northern latitude steep passes
    if initial_rate > 60:  # Very rapid change (steep passes, northern latitudes)
        prediction_seconds = 0.5  # 500ms - longer prediction for steep passes
    elif initial_rate > 30:   # Moderate rapid change
        prediction_seconds = 0.35  # 350ms
    elif initial_rate > 10:   # Normal rapid change
        prediction_seconds = 0.25  # 250ms (original)
    else:                      # Slow change
        prediction_seconds = 0.15  # 150ms
    
    # Calculate doppler rate using the adaptive prediction time
    future_time = ephem.Date(myloc.date + prediction_seconds / 86400.0)
    myloc_future = myloc.copy()
    myloc_future.date = future_time
    ephemdata.compute(myloc_future)
    future_doppler = freq_at_sat - ephemdata.range_velocity * freq_at_sat / C
    
    # Calculate rate and predict
    doppler_rate = (future_doppler - current_doppler) / prediction_seconds
    predicted_doppler = future_doppler
    
    return round(predicted_doppler)
## Calculates the tx doppler error   
def tx_doppler_val_calc(ephemdata, freq_at_sat, myloc):
    ephemdata.compute(myloc)
    doppler = format(float(ephemdata.range_velocity * freq_at_sat / C), '.2f')
    return doppler
## Calculates the rx doppler error   
def rx_doppler_val_calc(ephemdata, freq_at_sat, myloc):
    ephemdata.compute(myloc)
    doppler = format(float(-ephemdata.range_velocity * freq_at_sat / C),'.2f')
    return doppler
## Calculates sat elevation at observer
def sat_ele_calc(ephemdata, myloc):
    ephemdata.compute(myloc)
    ele = format(ephemdata.alt/ math.pi * 180.0,'.2f' )
    return ele    
## Calculates sat azimuth at observer
def sat_azi_calc(ephemdata, myloc):
    ephemdata.compute(myloc)
    azi = format(ephemdata.az/ math.pi * 180.0,'.2f' )
    return azi
## Calculates sat subpoint latitude
def sat_lat_calc(ephemdata, myloc):
    ephemdata.compute(myloc)
    return format(ephemdata.sublat/ math.pi * 180.0,'.1f' )  
## Calculates sat subpoint longitude
def sat_lon_calc(ephemdata, myloc):
    ephemdata.compute(myloc)
    return format(ephemdata.sublong/ math.pi * 180.0,'.1f' )
## Calculates sat height at observer
def sat_height_calc(ephemdata, myloc):
    ephemdata.compute(myloc)
    height = format(float(ephemdata.elevation)/1000.0,'.2f') 
    return height
## Calculates sat eclipse status
def sat_eclipse_calc(ephemdata, myloc):
    ephemdata.compute(myloc)
    eclipse = ephemdata.eclipsed
    if eclipse:
        return "☾"
    else:
        return "☀︎"
## Calculates sat footprint diameter
def footprint_radius_km(alt_km):
    return 6371 * np.arccos(6371 / (6371 + alt_km))
    
## Finds the three TLE lines for a satellite name in a TLE file
def find_tle_lines(lines, satname):
    #Return (name, line1, line2) for satname, or None.

    #Only name lines followed by a valid line 1 and line 2 are considered.
    #An exact name match wins. Otherwise the first name line that contains
    #satname is used (e.g. "ISS" -> "ISS (ZARYA)"), so a name that is a
    #prefix of another ("AO-7" vs "AO-73") no longer picks the wrong one
    #when an exact entry exists.
    
    lines = [l.rstrip('\r\n') for l in lines]
    entries = []
    for i in range(len(lines) - 2):
        if lines[i + 1].startswith('1 ') and lines[i + 2].startswith('2 ') \
                and not lines[i].startswith(('1 ', '2 ')):
            entries.append((lines[i], lines[i + 1], lines[i + 2]))
    wanted = satname.strip()
    for entry in entries:
        if entry[0].strip() == wanted:
            return entry
    for entry in entries:
        if wanted in entry[0]:
            return entry
    return None

## Calculates next sat pass at observer
def sat_next_event_calc(ephemdata, myloc):
    try:
        # Work on a private observer: the tracking thread computes Doppler from
        # the shared observer at the same time, and rewinding it by half an
        # orbit below would hand the tracking thread a position ~45 min old.
        # ephemdata must be a body that no other thread computes (see
        # Satellite.tledata_events), because next_pass() recomputes it.
        # Do not use ephemdata.copy(): in PyEphem 4.2.1 it corrupts memory.
        event_loc = myloc.copy()
        event_ephemdata = ephemdata
        event_epoch_time = datetime.now(timezone.utc)
        event_date_val = event_epoch_time.strftime('%Y/%m/%d %H:%M:%S.%f')[:-3]
        event_loc.date = ephem.Date(event_date_val)
        event_ephemdata.compute(event_loc)
        
        # Try to get next pass - this can fail with bad TLE data
        try:
            rise_time,rise_azi,tca_time,tca_alt,los_time,los_azi = event_loc.next_pass(event_ephemdata)
        except ValueError as e:
            if "trouble with those satellite parameters" in str(e):
                return "TLE Error"
            else:
                return "Pass Calc Error"
        
        # Check if any of the returned values are None
        if rise_time is None or tca_time is None or los_time is None:
            return "No Pass Data"
            
        rise_time = rise_time.datetime().replace(tzinfo=timezone.utc)
        tca_time = tca_time.datetime().replace(tzinfo=timezone.utc)
        los_time = los_time.datetime().replace(tzinfo=timezone.utc)
        ele = format(event_ephemdata.alt/ math.pi * 180.0,'.2f' )
        
        if float(ele) <= 0.0:
            #Display next rise
            aos_cnt_dwn = rise_time - event_epoch_time
            return "AOS in " + str(time.strftime('%H:%M:%S', time.gmtime(aos_cnt_dwn.total_seconds())))
        else:
            # Display TCA and LOS, as the sat is already on the horion next_pass() ignores the current pass. Therefore we shift the time back by half a orbit period :D
            orbital_period = int(86400/(event_ephemdata.n))
            event_epoch_time = datetime.now(timezone.utc) - timedelta(seconds=int(orbital_period/2))
            event_date_val = event_epoch_time.strftime('%Y/%m/%d %H:%M:%S.%f')[:-3]
            event_loc.date = ephem.Date(event_date_val)
            event_ephemdata.compute(event_loc)
            
            # Try second next_pass call with error handling
            try:
                rise_time,rise_azi,tca_time,tca_alt,los_time,los_azi = event_loc.next_pass(event_ephemdata)
            except ValueError as e:
                if "trouble with those satellite parameters" in str(e):
                    return "TLE Error"
                else:
                    return "Pass Calc Error"
            
            # Check if any of the returned values are None  
            if tca_time is None or los_time is None:
                return "No Pass Data"
                
            # Got right TCA and LOS, count down from the current time
            event_epoch_time = datetime.now(timezone.utc)
            tca_time = tca_time.datetime().replace(tzinfo=timezone.utc)
            los_time = los_time.datetime().replace(tzinfo=timezone.utc)
            tca_cnt_dwn = tca_time - event_epoch_time
            los_cnt_dwn = los_time - event_epoch_time
            if tca_cnt_dwn.days >= 0:
                return "TCA in " + str(time.strftime('%H:%M:%S', time.gmtime(tca_cnt_dwn.total_seconds())))
            else:
                return "LOS in " + str(time.strftime('%H:%M:%S', time.gmtime(los_cnt_dwn.total_seconds())))
    
    except Exception as e:
        # Catch any other unexpected errors
        return "Calc Error"
            
    return "Error"
