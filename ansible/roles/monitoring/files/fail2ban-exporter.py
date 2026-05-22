#!/usr/bin/env python3
"""Minimal fail2ban Prometheus exporter."""
import subprocess
import re
from http.server import HTTPServer, BaseHTTPRequestHandler


def get_metrics():
    out = []
    try:
        r = subprocess.run(
            ['sudo', 'fail2ban-client', 'status'],
            capture_output=True, text=True, timeout=5
        )
        m = re.search(r'Jail list:\s+(.+)', r.stdout)
        if not m:
            return out
        for jail in [j.strip() for j in m.group(1).split(',')]:
            r2 = subprocess.run(
                ['sudo', 'fail2ban-client', 'status', jail],
                capture_output=True, text=True, timeout=5
            )
            for pat, metric in [
                (r'Currently failed:\s+(\d+)',  'fail2ban_jail_failed_count'),
                (r'Currently banned:\s+(\d+)',   'fail2ban_jail_banned_count'),
                (r'Total failed:\s+(\d+)',       'fail2ban_jail_total_failed_count'),
                (r'Total banned:\s+(\d+)',        'fail2ban_jail_total_banned_count'),
            ]:
                mv = re.search(pat, r2.stdout)
                if mv:
                    out.append('%s{jail="%s"} %s' % (metric, jail, mv.group(1)))
    except Exception as e:
        out.append('# error: %s' % e)
    return out


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/metrics':
            body = '\n'.join(get_metrics()) + '\n'
            self.send_response(200)
            self.send_header('Content-Type', 'text/plain; version=0.0.4')
            self.end_headers()
            self.wfile.write(body.encode())
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, *a):
        pass


HTTPServer(('0.0.0.0', 9191), Handler).serve_forever()
