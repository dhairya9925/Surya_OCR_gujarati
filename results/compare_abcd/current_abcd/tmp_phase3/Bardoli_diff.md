# OCR Correction Diff Report

## Page 1

**Winner crop:** `retry_+60px` | **Score:** 0.910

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
| consonant_cluster_validity | 1.000 |

### Pattern Fixes

| Line | Rule | Original | Corrected |
|------|------|----------|-----------|
| 1 | `known_token_fix ('પુનાજ '→'પુનાજી ')` | અરજદારો :- (૧) મધુબેન પુનાજ બોડાણા | અરજદારો :- (૧) મધુબેન પુનાજી બોડાણા |
| 2 | `known_token_fix ('કાનાજ '→'કાનાજી ')` | તે કાનાજ ઠાકોરની પત્ની | તે કાનાજી ઠાકોરની પત્ની |
| 11 | `known_token_fix ('ઠે. મામલતદાર'→'ટે. મામલતદાર')` | ઠે. મામલતદાર દહેગામની કચેરી<b>,</b> | ટે. મામલતદાર દહેગામની કચેરી<b>,</b> |
| 11 | `html_tag_cleanup` | ટે. મામલતદાર દહેગામની કચેરી<b>,</b> | ટે. મામલતદાર દહેગામની કચેરી, |
| 16 | `known_token_fix ('(જના બ્લોક'→'(જૂના બ્લોક')` | (જના બ્લોક/સર્વે નં. ૬૧) ની જમીન પૈકીના વેચાણ અંગે | (જૂના બ્લોક/સર્વે નં. ૬૧) ની જમીન પૈકીના વેચાણ અંગે |
| 19 | `known_token_fix ('વાંઘેદારોની'→'વાંધેદારોની')` | અમો અરજદાર/વાંઘેદારોની સંયુક્ત સહિયારા માલિકી હક્ક, હિસ્સાની | અમો અરજદાર/વાંધેદારોની સંયુક્ત સહિયારા માલિકી હક્ક, હિસ્સાની |
| 21 | `known_token_fix ('વાંઘા અરજીથી'→'વાંધા અરજીથી')` | સામે અમો આપ સાહેબ સમક્ષ અમારી નીચે જણાવેલ વિગતોએ અને હકીકતોએ | સામે અમો આપ સાહેબ સમક્ષ અમારી નીચે જણાવેલ વિગતોએ અને હકીકતોએ |
| 13 | `babat_label_reorder` | જિલ્લા ગાંધીનગર, તાલુકા દહેગામના મોજે ગામ બારડોલી \|\| બાબત :- | બાબત:- જિલ્લા ગાંધીનગર, તાલુકા દહેગામના મોજે ગામ બારડોલી |

## Page 2

**Winner crop:** `default` | **Score:** 0.950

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
| consonant_cluster_validity | 1.000 |

### Pattern Fixes

| Line | Rule | Original | Corrected |
|------|------|----------|-----------|
| 9 | `known_token_fix ('પુનાજ '→'પુનાજી ')` | છતાં અમારા સહહિસ્સેદાર એવા અશઓકભાઇ પુનાજ બોડાણાના કથિચ હિસ્સ | છતાં અમારા સહહિસ્સેદાર એવા અશોકભાઇ પુનાજી બોડાણાના કથિચ હિસ્ |
| 9 | `known_token_fix ('અશઓકભાઇ'→'અશોકભાઇ')` | છતાં અમારા સહહિસ્સેદાર એવા અશઓકભાઇ પુનાજ બોડાણાના કથિચ હિસ્સ | છતાં અમારા સહહિસ્સેદાર એવા અશોકભાઇ પુનાજી બોડાણાના કથિચ હિસ્ |
| 12 | `reg_number_spacing` | આધારીતનો વેચાણ દસ્તાવેજ અનુ.નં.૩૫૩૨/૨૦૨૫ નો ત્રાહિત વ્યક્તિ  | આધારીતનો વેચાણ દસ્તાવેજ અનુ.નં.૩૫૩૨/૨૦૨૫ નો ત્રાહિત વ્યક્તિ  |
| 20 | `char_substitution ('٤'→'૪')` | (٤) | (૪) |
| 21 | `known_token_fix ('અશોકઊભાઇ'→'અશોકભાઇ')` | અશોકઊભાઇ પુનાજી નાઓની વડીલોપાર્જીત વારસાઇ હકકની હિન્દૂ અવિભક | અશોકભાઇ પુનાજી નાઓની વડીલોપાર્જીત વારસાઇ હકકની હિન્દૂ અવિભક્ |
| 27 | `known_token_fix ('દ્રાન્સફર'→'ટ્રાન્સફર')` | સદંતર અંધારામાં રાખીને ઉપજાવી કાઢેલ છે અને દ્રાન્સફર ઓફ પ્રો | સદંતર અંધારામાં રાખીને ઉપજાવી કાઢેલ છે અને ટ્રાન્સફર ઓફ પ્રો |
| 7 | `paragraph_sequence_normalized` | (૨) | (૩) |

## Page 3

**Winner crop:** `tight` | **Score:** 0.895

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
| consonant_cluster_validity | 1.000 |

### Pattern Fixes

| Line | Rule | Original | Corrected |
|------|------|----------|-----------|
| 5 | `known_token_fix ('બિનઅમલી કરતો'→'બિનઅમલી ઠરતો')` | બિનકબજાનો, બિનઅમલી કરતો હોય આવા કહેવાતા વેચાણ દસ્તાવેજની નોં | બિનકબજાનો, બિનઅમલી ઠરતો હોય આવા કહેવાતા વેચાણ દસ્તાવેજની નોં |
| 24 | `known_token_fix ('રજસ્ટર્ડ'→'રજિસ્ટર્ડ')` | હિસ્સો રજસ્ટર્ડ વેચાણ દસ્તાવેજથી ખરીદ કરેલ હોવા છતાં પણ તેવી | હિસ્સો રજિસ્ટર્ડ વેચાણ દસ્તાવેજથી ખરીદ કરેલ હોવા છતાં પણ તેવ |
| 26 | `known_token_fix ('કબન્ને મેળવવા'→'કબજો મેળવવા')` | વણવહેંચાયેલ હિસ્સાની જમીનનો કબન્ને મેળવવા માટે કાયદેસરની કાર | વણવહેંચાયેલ હિસ્સાની જમીનનો કબજો મેળવવા માટે કાયદેસરની કાર્ય |
| 28 | `known_token_fix ('છળ૮કપથી'→'છળકપથી')` | કબજો મેળવવા હક્કદાર થાય છે અને જો કોઇ એક સહમાલિક સંયુક્ત માલ | કબજો મેળવવા હક્કદાર થાય છે અને જો કોઇ એક સહમાલિક સંયુક્ત માલ |
| 32 | `known_token_fix ('સૃપ્રિમ'→'સુપ્રિમ')` | હકક કે કબજા હકક પરત્વે હકક કે અધિકાર પ્રાપ્ત થતા નથી. આમ, ના | હકક કે કબજા હકક પરત્વે હકક કે અધિકાર પ્રાપ્ત થતા નથી. આમ, ના |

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
| consonant_cluster_validity | 1.000 |

### Pattern Fixes

| Line | Rule | Original | Corrected |
|------|------|----------|-----------|
| 13 | `known_token_fix ('પુનાજ '→'પુનાજી ')` | મજકુર જમીન તે અમો અરજદારો તથા અશોકભાઇ પુનાજ બોડાણા નાઓની વડી | મજકુર જમીન તે અમો અરજદારો તથા અશોકભાઇ પુનાજી બોડાણા નાઓની વડ |
| 13 | `known_token_fix ('વડીલોપાર્જત'→'વડીલોપાર્જીત')` | મજકુર જમીન તે અમો અરજદારો તથા અશોકભાઇ પુનાજ બોડાણા નાઓની વડી | મજકુર જમીન તે અમો અરજદારો તથા અશોકભાઇ પુનાજી બોડાણા નાઓની વડ |
| 32 | `known_token_fix ('સંમૃતિ'→'સંમતિ')` | વગરવહેંચાયેલો હિસ્સો બાકીના સહમાલિકો એવા અમો અરજદારોની સંમૃત | વગરવહેંચાયેલો હિસ્સો બાકીના સહમાલિકો એવા અમો અરજદારોની સંમતિ |
| 8 | `paragraph_sequence_normalized` | (૪) | (૫) |

## Page 5

**Winner crop:** `default` | **Score:** 0.995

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
| consonant_cluster_validity | 1.000 |

### Pattern Fixes

| Line | Rule | Original | Corrected |
|------|------|----------|-----------|
| 6 | `known_token_fix ('ટ્રકડા'→'ટુકડા')` | કરવા કયારેય પ્રત્યક્ષ કે પરોક્ષ કોઇ સંમતિ આપેલ નથી તથા ગુજરા | કરવા કયારેય પ્રત્યક્ષ કે પરોક્ષ કોઇ સંમતિ આપેલ નથી તથા ગુજરા |
| 11 | `known_token_fix ('ટ્રક્ડાની'→'ટુકડાની')` | વગર બ્લોકની જમીન જેમાં ટ્રક્ડાની નોંધ છે અને જે ટ્રક્ડો પણ ક | વગર બ્લોકની જમીન જેમાં ટુકડાની નોંધ છે અને જે ટુકડો પણ કમી થ |
| 11 | `known_token_fix ('ટ્રક્ડો'→'ટુકડો')` | વગર બ્લોકની જમીન જેમાં ટ્રક્ડાની નોંધ છે અને જે ટ્રક્ડો પણ ક | વગર બ્લોકની જમીન જેમાં ટુકડાની નોંધ છે અને જે ટુકડો પણ કમી થ |
| 14 | `known_token_fix ('ભોગવડો'→'ભોગવટો')` | હિસ્સો અને કબજો ભોગવડો ધારણ કરતા હોવાથી અને અમો અરજદારો અશોક | હિસ્સો અને કબજો ભોગવટો ધારણ કરતા હોવાથી અને અમો અરજદારો અશોક |
| 23 | `known_token_fix ('સંયુકત'→'સંયુક્ત')` | જમીનના કાયદેસર રીતે ટુકડા પડી જાય તેમ છે અને અમો અરજદારોનો સ | જમીનના કાયદેસર રીતે ટુકડા પડી જાય તેમ છે અને અમો અરજદારોનો સ |
| 24 | `known_token_fix ('ટ્રકડા'→'ટુકડા')` | જમીન ઉપર ખેતી કરી અમારૂ જીવન નિર્વાહ ચલાવતા હોય વાદગ્રસ્ત જમ | જમીન ઉપર ખેતી કરી અમારૂ જીવન નિર્વાહ ચલાવતા હોય વાદગ્રસ્ત જમ |
| 30 | `reg_number_spacing` | વધુમાં મહેસુલ વિભાગના પરિપત્ર ક્રમાંક : અકત/૧૦૮૭/૧૪૧૫/જ (ભાગ | વધુમાં મહેસુલ વિભાગના પરિપત્ર ક્રમાંક : અકત/૧૦૮૭/૧૪૧૫/જ (ભાગ |

## Page 6

**Winner crop:** `retry_+30px` | **Score:** 0.934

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
| consonant_cluster_validity | 0.999 |

### Pattern Fixes

| Line | Rule | Original | Corrected |
|------|------|----------|-----------|
| 1 | `paragraph_marker_normalize_weird` | ( ક ) | (૬) |
| 4 | `known_token_fix ('કાર્યવાહી ચાલ રહેશે'→'કાર્યવાહી ચાલુ રહેશે')` | ભંગ થયેલ હોય તે સમયે અમલી કાયદાની જોગવાઇઓ મુજબની કાર્યવાહી ચ | ભંગ થયેલ હોય તે સમયે અમલી કાયદાની જોગવાઇઓ મુજબની કાર્યવાહી ચ |
| 23 | `reg_number_spacing` | તારીખ: /૦૬/૨૦૨૫ | તારીખ: /૦૬/૨૦૨૫ |

## Page 7

**Winner crop:** `expanded` | **Score:** 0.986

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
| consonant_cluster_validity | 0.999 |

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
| consonant_cluster_validity | 0.996 |

### Pattern Fixes

| Line | Rule | Original | Corrected |
|------|------|----------|-----------|
| 22 | `reg_number_spacing` | ના રોજ સબ રજીસ્ટ્રાર કચેરી સમક્ષ હાજર રહી દસ્તાવેજ અનુ.નં.૩૫ | ના રોજ સબ રજીસ્ટ્રાર કચેરી સમક્ષ હાજર રહી દસ્તાવેજ અનુ.નં.૩૫ |

## Page 9

**Winner crop:** `tight` | **Score:** 0.996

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
| consonant_cluster_validity | 0.999 |

### Pattern Fixes

| Line | Rule | Original | Corrected |
|------|------|----------|-----------|
| 12 | `known_token_fix ('કરીયાદીની'→'ફરીયાદીની')` | કરીયાદીની જમીન પચાવી પાડવા બદઇરાદો સ્પષ્ટ છે અને આરોપી દ્વાર | ફરીયાદીની જમીન પચાવી પાડવા બદઇરાદો સ્પષ્ટ છે અને આરોપી દ્વાર |
| 13 | `known_token_fix ('વેચારીક'→'વૈચારીક')` | પચાવી પાડવા રચવામાં આવેલ સુવ્યવસ્થિત વેચારીક ષડયંત્રના ભાગરૂ | પચાવી પાડવા રચવામાં આવેલ સુવ્યવસ્થિત વૈચારીક ષડયંત્રના ભાગરૂ |
| 25 | `known_token_fix ('સામાન્ય ૨કમ'→'સામાન્ય રકમ')` | વેચાણ કિંમતના અવેજની સામાન્ય ૨કમ ચુકવી દસ્તાવેજ કરી લીધા બાદ | વેચાણ કિંમતના અવેજની સામાન્ય રકમ ચુકવી દસ્તાવેજ કરી લીધા બાદ |
| 31 | `reg_number_spacing` | તારીખ: /૦૬/૨૦૨૫ | તારીખ: /૦૬/૨૦૨૫ |

## Page 10

**Winner crop:** `default` | **Score:** 0.475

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
| consonant_cluster_validity | 0.500 |

