# OCR Correction Diff Report

## Page 1

**Winner crop:** `retry_+60px` | **Score:** 0.909

| Signal | Value |
|--------|-------|
| ocr_confidence | 0.981 |
| script_purity | 0.997 |
| gujarati_block_ratio | 0.998 |
| matra_density | 1.000 |
| dict_hits | 0.962 |
| mixed_script_penalty | 0.966 |
| paragraph_marker_quality | 0.550 |
| marker_anomaly_penalty | 0.333 |

### Pattern Fixes

| Line | Rule | Original | Corrected |
|------|------|----------|-----------|
| 1 | `known_token_fix ('પુનાજ '→'પુનાજી ')` | અરજદારો :- (૧) મધુબેન પુનાજ બોડાણા | અરજદારો :- (૧) મધુબેન પુનાજી બોડાણા |
| 11 | `known_token_fix ('ે. મામલતદાર'→'ટે. મામલતદાર')` | ઠે. મામલતદાર દહેગામની કચેરી<b>,</b> | ઠટે. મામલતદાર દહેગામની કચેરી<b>,</b> |
| 13 | `babat_label_reorder` | જિલ્લા ગાંધીનગર, તાલુકા દહેગામના મોજે ગામ બારડોલી \|\| બાબત :- | બાબત:- જિલ્લા ગાંધીનગર, તાલુકા દહેગામના મોજે ગામ બારડોલી |

## Page 2

**Winner crop:** `default` | **Score:** 0.949

| Signal | Value |
|--------|-------|
| ocr_confidence | 0.982 |
| script_purity | 1.000 |
| gujarati_block_ratio | 0.999 |
| matra_density | 1.000 |
| dict_hits | 0.987 |
| mixed_script_penalty | 1.000 |
| paragraph_marker_quality | 0.883 |
| marker_anomaly_penalty | 0.333 |

### Pattern Fixes

| Line | Rule | Original | Corrected |
|------|------|----------|-----------|
| 9 | `known_token_fix ('પુનાજ '→'પુનાજી ')` | છતાં અમારા સહહિસ્સેદાર એવા અશઓકભાઇ પુનાજ બોડાણાના કથિચ હિસ્સ | છતાં અમારા સહહિસ્સેદાર એવા અશોકભાઇ પુનાજી બોડાણાના કથિચ હિસ્ |
| 9 | `known_token_fix ('અશઓકભાઇ'→'અશોકભાઇ')` | છતાં અમારા સહહિસ્સેદાર એવા અશઓકભાઇ પુનાજ બોડાણાના કથિચ હિસ્સ | છતાં અમારા સહહિસ્સેદાર એવા અશોકભાઇ પુનાજી બોડાણાના કથિચ હિસ્ |
| 12 | `reg_number_spacing` | આધારીતનો વેચાણ દસ્તાવેજ અનુ.નં.૩૫૩૨/૨૦૨૫ નો ત્રાહિત વ્યક્તિ  | આધારીતનો વેચાણ દસ્તાવેજ અનુ.નં.૩૫૩૨/૨૦૨૫ નો ત્રાહિત વ્યક્તિ  |
| 21 | `known_token_fix ('અશોકઊભાઇ'→'અશોકભાઇ')` | અશોકઊભાઇ પુનાજી નાઓની વડીલોપાર્જીત વારસાઇ હકકની હિન્દૂ અવિભક | અશોકભાઇ પુનાજી નાઓની વડીલોપાર્જીત વારસાઇ હકકની હિન્દૂ અવિભક્ |
| 7 | `paragraph_sequence_duplicate` | (૨) | (૩) |

## Page 3

**Winner crop:** `tight` | **Score:** 0.894

| Signal | Value |
|--------|-------|
| ocr_confidence | 0.986 |
| script_purity | 0.702 |
| gujarati_block_ratio | 0.789 |
| matra_density | 1.000 |
| dict_hits | 0.744 |
| mixed_script_penalty | 1.000 |
| paragraph_marker_quality | 1.000 |
| marker_anomaly_penalty | 1.000 |

### Pattern Fixes

| Line | Rule | Original | Corrected |
|------|------|----------|-----------|
| 24 | `known_token_fix ('રજસ્ટર્ડ'→'રજિસ્ટર્ડ')` | હિસ્સો રજસ્ટર્ડ વેચાણ દસ્તાવેજથી ખરીદ કરેલ હોવા છતાં પણ તેવી | હિસ્સો રજિસ્ટર્ડ વેચાણ દસ્તાવેજથી ખરીદ કરેલ હોવા છતાં પણ તેવ |

## Page 4

**Winner crop:** `default` | **Score:** 0.995

| Signal | Value |
|--------|-------|
| ocr_confidence | 0.982 |
| script_purity | 1.000 |
| gujarati_block_ratio | 1.000 |
| matra_density | 1.000 |
| dict_hits | 0.990 |
| mixed_script_penalty | 1.000 |
| paragraph_marker_quality | 1.000 |
| marker_anomaly_penalty | 1.000 |

### Pattern Fixes

| Line | Rule | Original | Corrected |
|------|------|----------|-----------|
| 13 | `known_token_fix ('પુનાજ '→'પુનાજી ')` | મજકુર જમીન તે અમો અરજદારો તથા અશોકભાઇ પુનાજ બોડાણા નાઓની વડી | મજકુર જમીન તે અમો અરજદારો તથા અશોકભાઇ પુનાજી બોડાણા નાઓની વડ |
| 8 | `paragraph_sequence_duplicate` | (૪) | (૫) |

## Page 5

**Winner crop:** `default` | **Score:** 0.994

| Signal | Value |
|--------|-------|
| ocr_confidence | 0.981 |
| script_purity | 1.000 |
| gujarati_block_ratio | 1.000 |
| matra_density | 1.000 |
| dict_hits | 0.992 |
| mixed_script_penalty | 1.000 |
| paragraph_marker_quality | 1.000 |
| marker_anomaly_penalty | 1.000 |

### Pattern Fixes

| Line | Rule | Original | Corrected |
|------|------|----------|-----------|
| 23 | `known_token_fix ('સંયુકત'→'સંયુક્ત')` | જમીનના કાયદેસર રીતે ટુકડા પડી જાય તેમ છે અને અમો અરજદારોનો સ | જમીનના કાયદેસર રીતે ટુકડા પડી જાય તેમ છે અને અમો અરજદારોનો સ |
| 30 | `reg_number_spacing` | વધુમાં મહેસુલ વિભાગના પરિપત્ર ક્રમાંક : અકત/૧૦૮૭/૧૪૧૫/જ (ભાગ | વધુમાં મહેસુલ વિભાગના પરિપત્ર ક્રમાંક : અકત/૧૦૮૭/૧૪૧૫/જ (ભાગ |

## Page 6

**Winner crop:** `retry_+30px` | **Score:** 0.932

| Signal | Value |
|--------|-------|
| ocr_confidence | 0.969 |
| script_purity | 1.000 |
| gujarati_block_ratio | 1.000 |
| matra_density | 1.000 |
| dict_hits | 0.949 |
| mixed_script_penalty | 1.000 |
| paragraph_marker_quality | 0.825 |
| marker_anomaly_penalty | 0.250 |

### Pattern Fixes

| Line | Rule | Original | Corrected |
|------|------|----------|-----------|
| 23 | `reg_number_spacing` | તારીખ: /૦૬/૨૦૨૫ | તારીખ: /૦૬/૨૦૨૫ |

## Page 7

**Winner crop:** `expanded` | **Score:** 0.984

| Signal | Value |
|--------|-------|
| ocr_confidence | 0.967 |
| script_purity | 1.000 |
| gujarati_block_ratio | 1.000 |
| matra_density | 1.000 |
| dict_hits | 0.925 |
| mixed_script_penalty | 1.000 |
| paragraph_marker_quality | 1.000 |
| marker_anomaly_penalty | 1.000 |

### Pattern Fixes

| Line | Rule | Original | Corrected |
|------|------|----------|-----------|
| 19 | `known_token_fix ('સંયુકત'→'સંયુક્ત')` | અમો ફરીયાદી અમારા તથા અમારા અન્ય કુટુંબીજનોના સંયુકત નામથી ડ | અમો ફરીયાદી અમારા તથા અમારા અન્ય કુટુંબીજનોના સંયુક્ત નામથી  |
| 24 | `known_token_fix ('સંયુકત'→'સંયુક્ત')` | મધુબેન પુનાજી તથા મંજુલાબેન પુનાજી નાઓના સંયુકત નામે રેવન્યુ | મધુબેન પુનાજી તથા મંજુલાબેન પુનાજી નાઓના સંયુક્ત નામે રેવન્ય |
| 25 | `known_token_fix ('સંયુકત'→'સંયુક્ત')` | આવેલ છે તેમજ સદરહુ જમીનોનો કબજો ભોગવટો પણ અમો સંયુકતમાં ધરાવ | આવેલ છે તેમજ સદરહુ જમીનોનો કબજો ભોગવટો પણ અમો સંયુક્તમાં ધરા |
| 15 | `babat_label_reorder` | બી.એન.એસ. ની કલમ-૩૧૬(૨), ૩૧૮(૪), ૩૩૮, \|\| બાબત :- | બાબત:- બી.એન.એસ. ની કલમ-૩૧૬(૨), ૩૧૮(૪), ૩૩૮, |

## Page 8

**Winner crop:** `expanded` | **Score:** 0.996

| Signal | Value |
|--------|-------|
| ocr_confidence | 0.989 |
| script_purity | 1.000 |
| gujarati_block_ratio | 1.000 |
| matra_density | 1.000 |
| dict_hits | 0.989 |
| mixed_script_penalty | 1.000 |
| paragraph_marker_quality | 1.000 |
| marker_anomaly_penalty | 1.000 |

### Pattern Fixes

| Line | Rule | Original | Corrected |
|------|------|----------|-----------|
| 22 | `reg_number_spacing` | ના રોજ સબ રજીસ્ટ્રાર કચેરી સમક્ષ હાજર રહી દસ્તાવેજ અનુ.નં.૩૫ | ના રોજ સબ રજીસ્ટ્રાર કચેરી સમક્ષ હાજર રહી દસ્તાવેજ અનુ.નં.૩૫ |

## Page 9

**Winner crop:** `tight` | **Score:** 0.995

| Signal | Value |
|--------|-------|
| ocr_confidence | 0.984 |
| script_purity | 1.000 |
| gujarati_block_ratio | 1.000 |
| matra_density | 1.000 |
| dict_hits | 0.990 |
| mixed_script_penalty | 1.000 |
| paragraph_marker_quality | 1.000 |
| marker_anomaly_penalty | 1.000 |

### Pattern Fixes

| Line | Rule | Original | Corrected |
|------|------|----------|-----------|
| 31 | `reg_number_spacing` | તારીખ: /૦૬/૨૦૨૫ | તારીખ: /૦૬/૨૦૨૫ |

## Page 10

**Winner crop:** `default` | **Score:** 0.450

| Signal | Value |
|--------|-------|
| ocr_confidence | 0.000 |
| script_purity | 0.500 |
| gujarati_block_ratio | 0.500 |
| matra_density | 0.500 |
| dict_hits | 0.500 |
| mixed_script_penalty | 1.000 |
| paragraph_marker_quality | 0.500 |
| marker_anomaly_penalty | 1.000 |

