"""Generate exact ECMA-262 property aliases from the pinned Unicode files.
The allowlist follows ECMA-262 text-processing tables 65-67. Neither Unicode
loose matching nor arbitrary binary property names apply to RegExp literals."""
from fetch import get
from pathlib import Path
def entries(stem,checksum):
    p=get(stem+'-17.0.0.txt','https://www.unicode.org/Public/17.0.0/ucd/'+stem+'.txt',checksum)
    for line in p.read_text().splitlines():
        data=line.partition('#')[0]
        if ';' in data:yield [x.strip() for x in data.split(';')]
allow=set('''AHex Alpha Bidi_C Bidi_M CI Cased CWCF CWCM CWL CWKCF CWT CWU Dash DI Dep Dia Emoji EComp
EMod EBase EPres ExtPict Ext Gr_Base Gr_Ext Hex IDSB IDST IDC IDS Ideo Join_C LOE Lower Math NChar
Pat_Syn Pat_WS QMark Radical RI STerm SD Term UIdeo Upper VS WSpace XIDC XIDS'''.split())
props={x:0 for x in []}
def add(names,bit):
    for key in names:props[key]=props.get(key,0)|bit
for row in entries('PropertyAliases','4441f573caf952ffece1d7c892e7715bd7136dfc26f96eb6f268bf1e474715fb'):
    if row[0] in allow:add(row,1);allow.remove(row[0])
assert not allow
add(('ASCII','Assigned','Any'),1)
for group,*values in entries('PropertyValueAliases','64e9a5f76f7a1e8b5a47d6a1f9a26522a251208f5276bdfa1559dac7cf2e827a'):
    if group in ('gc','sc'):add(values,2 if group=='gc' else 4)
add(('Basic_Emoji','Emoji_Keycap_Sequence','RGI_Emoji_Modifier_Sequence','RGI_Emoji_Flag_Sequence',
    'RGI_Emoji_Tag_Sequence','RGI_Emoji_ZWJ_Sequence','RGI_Emoji'),8)
# length / leading byte dispatch keeps the generated function compact.
buckets={}
for name,flags in sorted(props.items()):
    assert name and name.isascii() and all(c.isalnum() or c=='_' for c in name)
    buckets.setdefault((len(name)<<8)+ord(name[0]),[]).append((name,flags))
lines=['// Unicode 17.0.0 Property[Value]Aliases.txt. See LICENSE-UNICODE and scripts/properties.py.',
       'namespace globin','priv fn property_kind(word: [u8]) -> u32 {',
       '    if word.is_empty() || word.len() > 64 { return 0 }',
       '    match (word.len() << 8) | word[0].to_u64() {']
for key,items in sorted(buckets.items()):
    lines.append(f'        {key} => {{')
    for name,flag in items:lines.append(f'            if word.eq("{name}") {{ return {flag} }}')
    lines.extend(['            0','        }'])
lines+=['        _ => 0','    }','}']
Path('src/properties.blood').write_text('\n'.join(lines)+'\n')
print(len(props),'exact spellings')
