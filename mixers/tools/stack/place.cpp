// Millimetres, relative to the panel origin. Minimise lead length and layer changes
// while keeping clear of panel hardware, back-side solder landings and legends.
#include <algorithm>
#include <array>
#include <cmath>
#include <iostream>
#include <map>
#include <random>
#include <vector>
using namespace std;
struct Pt {
  double x, y;
};
struct Rect {
  double x, y, X, Y;
};
struct Site {
  double x, y;
  int a;
};
struct Edge {
  int pad, j, q;
  double weight;
};
struct Part {
  string ref;
  bool fixed, th;
  Site s;
  vector<Pt> pin[8];
  Rect bb[8];
  vector<Edge> edges;
  map<string, int> ids;
  Pt at(int k) const {
    auto p = pin[s.a][k];
    return {s.x + p.x, s.y + p.y};
  }
  int own = -1;
  Rect box() const {
    auto b = bb[s.a];
    return {s.x + b.x, s.y + b.y, s.x + b.X, s.y + b.Y};
  }
};
vector<Part> parts;
map<string, int> indexOf;
vector<int> freeIDs;
vector<Rect> forbidden[2];
Rect board;
mt19937 gen;
double rand01() { return gen() / 4294967296.; }
double rho;
double conflict(Rect a, Rect b, double space) {
  double x = min(a.X, b.X) - max(a.x, b.x) + space;
  if (x <= 0)
    return 0;
  double y = min(a.Y, b.Y) - max(a.y, b.y) + space;
  if (y <= 0)
    return 0;
  return .55 + min(x, y) * 1.5 + x * y;
}
double score(int i) {
  auto &p = parts[i];
  auto r = p.box();
  int side = p.s.a / 4;
  if (r.x < board.x + .065 || r.X > board.X - .065 || r.y < board.y + .08 || r.Y > board.Y - .08)
    return 1e10;
  double bad = 0, w = 0;
  for (auto &b : forbidden[side])
    bad += conflict(r, b, .05);
  for (auto j : freeIDs) {
    auto &q = parts[j];
    if (j == i || q.s.a / 4 != side || abs(q.s.x - p.s.x) > 6.5 || abs(q.s.y - p.s.y) > 6.5)
      continue;
    bad += conflict(r, q.box(), .08);
  }
  for (auto e : p.edges) {
    auto &q = parts[e.j];
    auto a = p.at(e.pad), b = q.at(e.q);
    double x = abs(a.x - b.x), y = abs(a.y - b.y);
    double l = max(x, y) + .42 * min(x, y);
    w += e.weight * (l + .011 * l * l + ((!q.th && side != q.s.a / 4) ? 4. : 0));
  }
  return bad * rho + w;
}
int main(int argc, char **argv) {
  bool ctrl = atoi(argv[1]) == 0;
  gen.seed(atoi(argv[2]));
  cin >> board.x >> board.y >> board.X >> board.Y;
  int n, m;
  cin >> n;
  for (int k = 0; k < n; k++) {
    int z;
    Rect b;
    cin >> z >> b.x >> b.y >> b.X >> b.Y;
    forbidden[z].push_back(b);
  }
  cin >> m;
  parts.resize(m);
  map<int, vector<pair<int, int>>> nets;
  for (int i = 0; i < m; i++) {
    auto &p = parts[i];
    int count;
    cin >> p.ref >> p.fixed >> count;
    indexOf[p.ref] = i;
    p.th = p.ref[0] == 'J' || p.ref[0] == 'S' || p.ref.substr(0, 2) == "RV";
    for (int k = 0; k < count; k++) {
      string id;
      int net;
      cin >> id >> net;
      p.ids[id] = k;
      if (net >= 0)
        nets[net].push_back({i, k});
    }
    if (p.fixed) {
      int z;
      double x, y, a;
      cin >> z >> x >> y >> a;
      p.s = {0, 0, z * 4};
      if (!p.th)
        p.s = {0, 0, z * 4};
      for (int j = 0; j < count; j++) {
        Pt q;
        cin >> q.x >> q.y;
        p.pin[p.s.a].push_back(q);
      }
    } else {
      for (int a = 0; a < 8; a++) {
        auto &b = p.bb[a];
        cin >> b.x >> b.y >> b.X >> b.Y;
        for (int j = 0; j < count; j++) {
          Pt q;
          cin >> q.x >> q.y;
          p.pin[a].push_back(q);
        }
      }
      freeIDs.push_back(i);
      int row = p.ref.find_first_of("1234567");
      p.s = {12 + rand01() * 26, min(112., 18. + (p.ref[row] - '1') * 16), ctrl ? 4 : 0};
    }
  }
  for (auto &[n, list] : nets)
    for (auto [i, p] : list)
      for (auto [j, k] : list)
        if (i != j) {
          auto ref = parts[j].ref;
          double w = 1.0 / (list.size() - 1);
          if (ref[0] == 'U')
            w *= 1.6;
          if (!ctrl &&
              (ref == "U708" || ref.size() == 4 && ref[0] == 'U' && ref.substr(2) == "01")) {
            string no;
            for (auto &[str, id] : parts[j].ids)
              if (id == k)
                no = str;
            if (no == "2" || no == "6" || no == "9" || no == "13")
              w *= 5;
          }
          parts[i].edges.push_back({p, j, k, w});
        }
  cin >> n;
  for (int k = 0; k < n; k++) {
    string a, b, p;
    cin >> a >> p >> b;
    int u = indexOf.at(a), c = indexOf.at(b);
    parts[c].own = u;
    parts[c].edges.push_back({parts[c].ids.at("1"), u, parts[u].ids.at(p), 18});
  }
  // Decouple the regulator and group the reverse protection, bulk and ceramic parts.
  auto couple = [](string a, string ap, string b, string bp, double w) {
    int i = indexOf.at(a), j = indexOf.at(b);
    parts[i].edges.push_back({parts[i].ids.at(ap), j, parts[j].ids.at(bp), w});
    parts[j].edges.push_back({parts[j].ids.at(bp), i, parts[i].ids.at(ap), w});
  };
  if (!ctrl) {
    for (int k : {0, 1}) {
      string fb = k ? "FB702" : "FB701";
      for (int j = 0; j < 3; j++)
        couple(fb, "2", "C" + to_string(712 + 3 * k + j), j == 0 && k ? "2" : "1", 1.3);
    }
    couple("U712", "1", "C718", "1", 4);
    couple("U712", "3", "C721", "1", 4);
    couple("U712", "3", "R776", "1", 1);
  }
  for (int step = 0; step < 140; step++) {
    double t = step / 139.;
    double temp = 12 * pow(.001, t), range = 18 * pow(.04, t);
    rho = 1.5 * pow(320, t);
    for (int it = 0; it < 55 * int(freeIDs.size()); it++) {
      int i = freeIDs[gen() % freeIDs.size()];
      auto &p = parts[i];
      auto old = p.s;
      auto next = old;
      next.x = round(10 * (old.x + (rand01() - .5) * range * 2)) * .1;
      next.y = round(10 * (old.y + (rand01() - .5) * range * 2)) * .1;
      if (rand01() < .35)
        next.a = 4 * (old.a / 4) + gen() % 4;
      if (!ctrl && rand01() < .08)
        next.a ^= 4;
      if (rand01() < .07) {
        next.x = old.x;
        next.y = old.y;
        next.a = 4 * (old.a / 4) + gen() % 4;
      }
      if (p.own >= 0) {
        auto e = p.edges.back();
        auto a = parts[e.j].at(e.q);
        next.a = 4 * (parts[e.j].s.a / 4) + gen() % 4;
        if (rand01() < .4) {
          next.x = round((a.x + 7 * rand01() - 3.5) * 10) * .1;
          next.y = round((a.y + 7 * rand01() - 3.5) * 10) * .1;
        }
      }
      double before = score(i);
      p.s = next;
      double after = score(i);
      if (after > before && rand01() >= exp((before - after) / temp))
        p.s = old;
    }
  }
  rho = 1e6;
  for (int pass = 0; pass < 4; pass++)
    for (int i : freeIDs)
      if (score(i) > 1e5) {
        auto &p = parts[i];
        auto old = p.s, best = old;
        double cost = score(i);
        for (int a = ctrl ? 4 : 0; a < 8; a++)
          for (int x = -65; x <= 65; x += 2)
            for (int y = -65; y <= 65; y += 2) {
              if (p.own >= 0 && parts[p.own].s.a / 4 != a / 4)
                continue;
              p.s = {old.x + x * .1, old.y + y * .1, a};
              double c = score(i);
              if (c < cost) {
                best = p.s;
                cost = c;
              }
            }
        p.s = best;
      }
  double sum = 0;
  for (auto i : freeIDs) {
    auto &p = parts[i];
    auto s = p.s;
    sum += score(i);
    if (score(i) > 1e5)
      cerr << "collision " << p.ref << " " << s.x << " " << s.y << endl;
    if (p.own >= 0) {
      auto e = p.edges.back();
      auto a = p.at(e.pad), b = parts[e.j].at(e.q);
      if (hypot(a.x - b.x, a.y - b.y) > 3.4)
        cerr << "long " << p.ref << " " << hypot(a.x - b.x, a.y - b.y) << endl;
    }
    cout << p.ref << " " << s.x << " " << s.y << " " << (s.a % 4) * 90 << " " << s.a / 4 << "\n";
  }
  cerr << "cost " << sum << endl;
}
