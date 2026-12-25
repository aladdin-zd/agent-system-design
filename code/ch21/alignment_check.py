from glyph_normalizer import pad_monospace

# Both lines now align:
print(f"| {pad_monospace('Şəki', 12)} | {pad_monospace('142.50 ha', 10, 'right')} |")
print(f"| {pad_monospace('Baki', 12)} | {pad_monospace('89.20 ha', 10, 'right')} |")
# Output:
# | Şəki         |  142.50 ha |
# | Baki         |   89.20 ha |
