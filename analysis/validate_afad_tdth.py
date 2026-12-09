"""Validate original AFAD TDTH PGA table exported by the researcher.

No prefilled earthquake values. Accepts a UTF-8 CSV with explicit columns:
mahalle_adi,pga_g. The values must be transcribed from original AFAD TDTH
output for a single documented ground-motion level, NOT an earthquake catalog.
"""
import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd


def validate(table: pd.DataFrame) -> pd.DataFrame:
    required = {'mahalle_adi', 'pga_g'}
    if not required.issubset(table.columns):
        raise ValueError(f'Missing required fields: {sorted(required - set(table.columns))}')
    result = table[['mahalle_adi', 'pga_g']].copy()
    result['mahalle_adi'] = result['mahalle_adi'].astype('string').str.strip()
    if result['mahalle_adi'].isna().any() or result['mahalle_adi'].eq('').any():
        raise ValueError('No missing/blank names allowed')
    if result['mahalle_adi'].duplicated().any():
        raise ValueError('Duplicate neighbourhood names: use stable municipality IDs and review')
    result['pga_g'] = pd.to_numeric(result['pga_g'], errors='raise')
    if result['pga_g'].isna().any() or (~result['pga_g'].between(0, 10)).any():
        raise ValueError('Missing or implausible PGA (g); do not impute unknown values')
    return result


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--input', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--ground-motion-level', required=True, help='Official AFAD level, e.g. DD-2; verify on original export')
    p.add_argument('--date-of-afad-export', required=True, help='YYYY-MM-DD, from original export')
    p.add_argument('--source-document', required=True, help='Name/path of original AFAD export kept with your research')
    args = p.parse_args()
    if not args.input.is_file():
        raise FileNotFoundError('Original verified AFAD CSV is missing; no example PGA values are supplied')
    result = validate(pd.read_csv(args.input, encoding='utf-8-sig'))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(args.output, index=False, encoding='utf-8-sig')
    record = {'producer':'AFAD', 'product':'Türkiye Deprem Tehlike Haritası (TDTH)',
              'source_url':'https://tdth.afad.gov.tr/', 'level':args.ground_motion_level,
              'afad_export_date':args.date_of_afad_export,
              'original_source_document':args.source_document,
              'original_csv_sha256':hashlib.sha256(args.input.read_bytes()).hexdigest(),
              'validated_at_utc':datetime.now(timezone.utc).isoformat(),
              'rows':len(result), 'unit':'g',
              'warning':'PGA is hazard, not risk or building-collapse probability; representative points and sampling method must be documented.'}
    args.output.with_suffix('.source.json').write_text(json.dumps(record,ensure_ascii=False,indent=2), encoding='utf-8')
    print(f'Validated {len(result)} AFAD PGA records: {args.output}')

if __name__ == '__main__':
    main()
