// Simulated annealing for place.py. Reads a problem on stdin, writes "part x y angle side" lines.
// A cell is one part, or the same part in every copy of a repeated channel. Copies move together.
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <iostream>
#include <random>
#include <string>
#include <vector>
using namespace std;
struct Pad { double x, y; int net; };
struct Part { string name; double box[4]; vector<pair<double,double>> pads; double x, y; int a, side, cell, fixedp; double dy; bool big = false;
              double r[4]; vector<pair<double,double>> pos; vector<int> nets; };
struct Obs { double r[4]; int sides; };
static vector<pair<double,double>> W;   // walls: x of a pin row and the cost of a net that crosses it
struct Net { double w; vector<pair<int,int>> pins; double cost; };
struct Stripe { int part, pad; double lo, hi, w; };
struct Cell { vector<int> parts; double small; };
static vector<Part> P; static vector<Obs> O; static vector<Net> N; static vector<Stripe> S; static vector<Cell> C;
static vector<vector<int>> stripesOf; static vector<vector<pair<int,double>>> mates;   // mates: parts that belong on the same side, and the cost if they are not
// through: cost per mm2 of parts back to back, which leaves no room for vias
static double L, T, R, B, margin, backCost, through; static int backs; static double firm = 1;   // extra weight while chips settle between obstacles and each other
static void turn(double x, double y, int a, int side, double &X, double &Y) {
  if (side) x = -x;                       // flip left to right, then turn as KiCad does (y points down)
  switch (a & 3) { case 0: X = x; Y = y; break; case 1: X = y; Y = -x; break; case 2: X = -x; Y = -y; break; default: X = -y; Y = x; }
}
static void refresh(Part &p) {
  double X, Y, U, V; turn(p.box[0], p.box[1], p.a, p.side, X, Y); turn(p.box[2], p.box[3], p.a, p.side, U, V);
  p.r[0] = p.x + min(X, U) - margin; p.r[2] = p.x + max(X, U) + margin; p.r[1] = p.y + min(Y, V) - margin; p.r[3] = p.y + max(Y, V) + margin;
  for (size_t i = 0; i < p.pads.size(); i++) { turn(p.pads[i].first, p.pads[i].second, p.a, p.side, X, Y); p.pos[i] = {p.x + X, p.y + Y}; }
}
// Spatial index: 4 mm bins per side, so an overlap test only sees the neighbours.
static const int GX = 16, GY = 32; static vector<int> bin[2][GX * GY], still[2][GX * GY]; static vector<int> stamp; static int stampNow = 0;
static void span(const double *r, int *b) { b[0] = clamp((int)((r[0] + 4) / 4), 0, GX - 1); b[1] = clamp((int)((r[1] + 1) / 4), 0, GY - 1);
  b[2] = clamp((int)((r[2] + 4) / 4), 0, GX - 1); b[3] = clamp((int)((r[3] + 1) / 4), 0, GY - 1); }
static void file(int i, bool in) { Part &p = P[i]; int b[4]; span(p.r, b);
  for (int y = b[1]; y <= b[3]; y++) for (int x = b[0]; x <= b[2]; x++) { auto &v = bin[p.side][y * GX + x];
    if (in) v.push_back(i); else { auto k = find(v.begin(), v.end(), i); *k = v.back(); v.pop_back(); } } }
static inline double lap(const double *a, const double *b) {
  double w = min(a[2], b[2]) - max(a[0], b[0]); if (w <= 0) return 0;
  double h = min(a[3], b[3]) - max(a[1], b[1]); if (h <= 0) return 0;
  return w * h + .35 * min(w, h);
}
static double overlapPart(int i, const vector<char> &skip) {   // against everything except cells being moved
  const Part &p = P[i]; double s = 0;
  double m = margin, e[4] = {L, T, R, B};
  s += 6 * (max(0., e[0] - p.r[0] - m) + max(0., e[1] - p.r[1] - m) + max(0., p.r[2] - m - e[2]) + max(0., p.r[3] - m - e[3]));
  int b[4], base = (int)P.size(); span(p.r, b); stampNow++; stamp[i] = stampNow;
  for (int y = b[1]; y <= b[3]; y++) for (int x = b[0]; x <= b[2]; x++) {
    for (int j : bin[p.side][y * GX + x]) if (stamp[j] != stampNow) { stamp[j] = stampNow; if (!skip[j]) s += lap(p.r, P[j].r) * (p.big && P[j].big ? firm : 1); }
    for (int j : still[p.side][y * GX + x]) if (stamp[base + j] != stampNow) { stamp[base + j] = stampNow; s += lap(p.r, O[j].r) * (p.big ? firm : 1); } }
  return s;
}
static double behind(int i) {                                 // area shared with parts on the other side
  if (!through) return 0; const Part &p = P[i]; double s = 0; int b[4]; span(p.r, b); stampNow++;
  for (int y = b[1]; y <= b[3]; y++) for (int x = b[0]; x <= b[2]; x++) for (int j : bin[!p.side][y * GX + x]) if (stamp[j] != stampNow) {
    stamp[j] = stampNow; const double *a = p.r, *c = P[j].r; double w = min(a[2], c[2]) - max(a[0], c[0]), h = min(a[3], c[3]) - max(a[1], c[1]); if (w > 0 && h > 0) s += w * h; }
  return s * through;
}
static double netCost(const Net &n) {
  double a = 1e9, b = 1e9, c = -1e9, d = -1e9;
  for (auto &q : n.pins) { auto &z = P[q.first].pos[q.second]; a = min(a, z.first); c = max(c, z.first); b = min(b, z.second); d = max(d, z.second); }
  double e = 0; for (auto &w : W) if (a < w.first - .6 && c > w.first + .6) e += w.second;
  return n.w * (c - a + d - b) + e;
}
static double own(int i) {
  const Part &p = P[i]; double s = p.side ? backCost * (p.box[2] - p.box[0]) * (p.box[3] - p.box[1]) : 0;
  for (auto &m : mates[i]) if (P[m.first].side != p.side) s += m.second;
  for (int k : stripesOf[i]) { double x = p.pos[S[k].pad].first; s += S[k].w * (max(0., S[k].lo - x) + max(0., x - S[k].hi)); }
  return s;
}
int main(int argc, char **argv) {
  mt19937_64 g(atoi(argv[1])); double seconds = atof(argv[2]);
  int np, no, nn, ns; string w;
  cin >> L >> T >> R >> B >> margin >> backs >> backCost >> through >> np >> no >> nn >> ns; int nw; cin >> nw; W.resize(nw); for (auto &w : W) cin >> w.first >> w.second;
  P.resize(np); int nc = 0;
  for (auto &p : P) { int k; cin >> p.name; for (double &v : p.box) cin >> v; cin >> p.x >> p.y >> p.a >> p.side >> p.cell >> p.fixedp >> p.dy >> k;
    p.pads.resize(k); p.pos.resize(k); for (auto &q : p.pads) cin >> q.first >> q.second; nc = max(nc, p.cell + 1); refresh(p); }
  O.resize(no); for (auto &o : O) { for (double &v : o.r) cin >> v; cin >> o.sides; }
  N.resize(nn); for (int i = 0; i < nn; i++) { int k; cin >> N[i].w >> k; N[i].pins.resize(k); for (auto &q : N[i].pins) { cin >> q.first >> q.second; auto &v = P[q.first].nets; if (find(v.begin(), v.end(), i) == v.end()) v.push_back(i); } }
  S.resize(ns); stripesOf.resize(np); for (int i = 0; i < ns; i++) { cin >> S[i].part >> S[i].pad >> S[i].lo >> S[i].hi >> S[i].w; stripesOf[S[i].part].push_back(i); }
  int nm; cin >> nm; mates.resize(np); while (nm--) { int a, b; double v; cin >> a >> b >> v; mates[a].push_back({b, v}); mates[b].push_back({a, v}); }
  C.resize(nc); for (int i = 0; i < np; i++) if (!P[i].fixedp) C[P[i].cell].parts.push_back(i);
  stamp.assign(np + no, 0); for (int i = 0; i < np; i++) if (!P[i].fixedp) file(i, true);
  for (int i = 0; i < no; i++) { int b[4]; span(O[i].r, b); for (int k = 0; k < 2; k++) if (O[i].sides >> k & 1) for (int y = b[1]; y <= b[3]; y++) for (int x = b[0]; x <= b[2]; x++) still[k][y * GX + x].push_back(i); }
  auto U = [&] { return uniform_real_distribution<double>(0, 1)(g); };
  vector<int> live; for (int i = 0; i < nc; i++) if (C[i].parts.size()) live.push_back(i);
  vector<int> big; for (int c : live) { Part &p = P[C[c].parts[0]]; if ((p.box[2] - p.box[0]) * (p.box[3] - p.box[1]) > 20) { big.push_back(c); for (int i : C[c].parts) P[i].big = true; } }
  bool warm = argc > 3;
  auto setCell = [&](int c, double x, double y, int a, int side) { for (int i : C[c].parts) { Part &p = P[i]; file(i, false); p.x = x; p.y = y + p.dy; p.a = a; p.side = side; refresh(p); file(i, true); } };
  auto snap = [](double v) { return round(v * 10) / 10; };
  if (!warm) for (int c : live) { double span = P[C[c].parts.back()].dy; setCell(c, snap(L + 3 + U() * (R - L - 6)), snap(T + 3 + U() * max(1., B - T - 6 - span)), g() & 3, backs ? g() & 1 : (int)P[C[c].parts[0]].side); }
  for (auto &n : N) n.cost = netCost(n);
  vector<char> skip(np, 0); vector<int> touched; vector<char> mark(nn, 0);
  double lambda = 1, temp = 1;
  auto part = [&](const vector<int> &cells) {   // overlap and own cost of all parts in these cells, pairs between them counted once
    double s = 0; vector<int> all; for (int c : cells) for (int i : C[c].parts) all.push_back(i);
    for (int i : all) skip[i] = 1;
    double o = 0; for (int i : all) { o += overlapPart(i, skip); s += own(i) + behind(i); }
    for (size_t a = 0; a < all.size(); a++) for (size_t b = a + 1; b < all.size(); b++) if (P[all[a]].side == P[all[b]].side) o += lap(P[all[a]].r, P[all[b]].r) * (P[all[a]].big && P[all[b]].big ? firm : 1);
    for (int i : all) skip[i] = 0;
    return s + lambda * o; };
  auto clock0 = chrono::steady_clock::now(); long it = 0; double f = 0;
  double T0 = warm ? 1.5 : 25, T1 = .02, L0 = warm ? 60 : 1.5, L1 = 500;
  while (true) {
    if (it++ % 256 == 0) { f = chrono::duration<double>(chrono::steady_clock::now() - clock0).count() / seconds; if (f >= 1) break;
      temp = T0 * pow(T1 / T0, f); lambda = L0 * pow(L1 / L0, min(1., f * 1.1)); firm = max(1., 25 / lambda); }
    vector<int> cells{(it & 7) == 0 && big.size() ? big[g() % big.size()] : live[g() % live.size()]}; Part &p = P[C[cells[0]].parts[0]];
    double ox = p.x, oy = p.y - p.dy; int oa = p.a, os = p.side; double x = ox, y = oy; int a = oa, side = os; int d = -1; double dx = 0, dy = 0; int da = 0, ds = 0;
    double m = U(), range = max(.15, 45 * pow(1 - f, 2.2)) * (warm ? .15 : 1);
    if (m < .62) { x = snap(ox + (U() * 2 - 1) * range); y = snap(oy + (U() * 2 - 1) * range); if (U() < .2) a = g() & 3; }
    else if (m < .78) a = (oa + 1 + g() % 3) & 3;
    else if (m < .84 && backs) { side = !os; if (U() < .5) { x = snap(ox + (U() * 2 - 1) * range); y = snap(oy + (U() * 2 - 1) * range); } }
    else { d = live[g() % live.size()]; if (d == cells[0] || C[d].parts.size() != C[cells[0]].parts.size()) continue; Part &q = P[C[d].parts[0]];
      if (!backs && q.side != p.side) continue;
      cells.push_back(d); dx = q.x; dy = q.y - q.dy; da = q.a; ds = q.side; }
    touched.clear(); for (int c : cells) for (int i : C[c].parts) for (int n : P[i].nets) if (!mark[n]) { mark[n] = 1; touched.push_back(n); }
    double before = part(cells); for (int n : touched) before += N[n].cost;
    if (d < 0) setCell(cells[0], x, y, a, side); else { setCell(cells[0], dx, dy, oa, ds); setCell(d, ox, oy, da, os); }
    double after = part(cells); vector<double> fresh(touched.size()); for (size_t i = 0; i < touched.size(); i++) after += fresh[i] = netCost(N[touched[i]]);
    if (after <= before || U() < exp((before - after) / temp)) { for (size_t i = 0; i < touched.size(); i++) N[touched[i]].cost = fresh[i]; }
    else { setCell(cells[0], ox, oy, oa, os); if (d >= 0) setCell(d, dx, dy, da, ds); }
    for (int n : touched) mark[n] = 0;
  }
  firm = 1; double wire = 0, over = 0, extra = 0; for (auto &n : N) wire += netCost(n);
  for (int i = 0; i < np; i++) if (!P[i].fixedp) { double o = overlapPart(i, skip); if (o > 1e-6) fprintf(stderr, "overlap %s %.3f\n", P[i].name.c_str(), o); over += o; extra += own(i) + behind(i) / 2; }
  fprintf(stderr, "score %.1f wire %.1f overlap %.4f other %.1f moves %ld\n", wire + extra + 1000 * over, wire, over, extra, it);
  printf("%.3f %.4f\n", wire + extra + 1000 * over, over);
  for (auto &p : P) if (!p.fixedp) printf("%s %.4f %.4f %d %d\n", p.name.c_str(), p.x, p.y, p.a * 90, p.side);
}
