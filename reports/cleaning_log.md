# Cleaning log: VAHAN monthly MOTOR CAR registrations by maker

- Read 4 files (2023-2026): 375 maker-year rows.
- Removed 3 placeholder maker row(s): ['XYZ1'].
- Reshaped month columns into rows: 4464 maker-month rows.
- Dropped 90 rows for December 2026 (files downloaded on 2 Dec 2026, month incomplete).
- Mapped 6 VAHAN maker names to 2 OEMs: ['MAHINDRA & MAHINDRA LIMITED', 'MAHINDRA ELECTRIC AUTOMOBILE LTD', 'MAHINDRA ELECTRIC MOBILITY LIMITED', 'TATA MOTORS LTD', 'TATA MOTORS PASSENGER VEHICLES LTD', 'TATA PASSENGER ELECTRIC MOBILITY LTD'].
- Built OEM table: 47 months x 3 series (Jan 2023 to Nov 2026).

## Data checks

- PASS [raw files] month columns vs file TOTAL column: difference 0
- PASS [maker table] missing values in ['month', 'maker', 'registrations']: 0
- PASS [maker table] unique on ['month', 'maker']: 0 duplicate rows
- PASS [maker table] negative values in 'registrations': 0
- PASS [OEM table] unique on ['month', 'oem']: 0 duplicate rows
- PASS [OEM table] month gaps: none
- PASS [OEM table] negative values in 'registrations': 0
