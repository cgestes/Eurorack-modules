// Rastouille S7.5. Grid costs use 0.1 mm cells. Geometry is in tenths of a mm.
// Every plated hole spans the stack. The inner ground planes carry the returns.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <map>
#include <queue>
#include <set>
#include <string>
#include <vector>
using namespace std;
constexpr int W = 805, H = 1101, N = W * H, L = 3;
int layers = 2;
using Id = int16_t;
struct Cell {
  Id slim = 0, wide = 0;
};
struct Point {
  double x, y;
};
struct Pad {
  Id n;
  string ref;
  int mask, x, y;
};
struct Pair {
  int a, b;
  double priority;
  int id;
};
struct Track {
  int a, b;
  Id n;
  int width;
};
vector<Pad> pads;
vector<Pair> edges;
vector<string> names = {"blocked"};
map<string, Id> ids;
Id ground;
Cell grid[L * N];
Id via[N];

int dista[N * L], parent[N * L], visited[N * L], age = 0;

int sx(int i) { return i % W; }
int sy(int i) { return i % N / W; }
int sz(int i) { return i / N; }
bool freeFor(Id q, Id n) { return q == 0 || q == n; }
void add(Id &dst, Id n) {
  if (dst == 0)
    dst = n;
  else if (dst != n)
    dst = -1;
}
bool power(Id n) {
  static const set<string> list = {"+12A",   "-12A",   "REG5",  "BOOST", "V15",
                                   "3V3",    "VIO3",   "VA5",   "VSYS",  "REF3",
                                   "NEG_IN", "POS_IN", "J4_PWR"};
  return list.count(names[n]);
}
void paint(int i, Id n, int m, double d, bool pad = false) {
  // Pad and track distance measured to the outer edge. Allow for grid chord
  // error.
  if (d < 4.64)
    add(via[i], pad && d < 3.6 ? -1 : n);
  if (d < 4.12)
    for (int z = 0; z < L; z++)
      if (m & (1 << z)) {
        Cell &q = grid[z * N + i];
        add(q.wide, n);
        if (d < 2.39)
          add(q.slim, n);
      }
}
void readpad(string s) {
  if (!ids.count(s)) {
    ids[s] = names.size();
    names.push_back(s);
  }
  string r;
  double x, y;
  int m, t;
  cin >> r >> m >> x >> y >> t;
  Id n = ids[s];
  int mx = round(x * 10), my = round(y * 10);
  if (m == 3)
    m = 7;
  pads.push_back({n, r, m, mx, my});
  vector<Point> p(t);
  double x0 = W, y0 = H, x1 = 0, y1 = 0;
  for (auto &a : p) {
    cin >> a.x >> a.y;
    a.x *= 10;
    a.y *= 10;
    x0 = min(x0, a.x);
    x1 = max(x1, a.x);
    y0 = min(y0, a.y);
    y1 = max(y1, a.y);
  }
  for (int j = max(0, int(y0) - 6); j <= min(H - 1, int(y1) + 6); j++)
    for (int i = max(0, int(x0) - 6); i <= min(W - 1, int(x1) + 6); i++) {
      bool inside = false;
      double d = 1e9;
      for (int k = 0; k < t; k++) {
        Point a = p[k], b = p[(k + 1) % t];
        double ux = b.x - a.x, uy = b.y - a.y, dx = i - a.x, dy = j - a.y;
        if ((a.y > j) != (b.y > j) && dx < ux * dy / uy)
          inside = !inside;
        double f =
            clamp((dx * ux + dy * uy) / (ux * ux + uy * uy + 1e-10), 0., 1.);
        dx -= f * ux;
        dy -= f * uy;
        d = min(d, dx * dx + dy * dy);
      }
      paint(i + j * W, n, m,
            inside ? 0 : sqrt(d) - (s.find("NC_") == 0 ? .55 : 0.), true);
    }
}
// A route records the cells it occupies at each candidate width. This makes
// it cheap to retract just the conflicting routes, preserving completed nets.
constexpr int BIG = L * N, VIA = 2 * BIG;
struct Site {
  vector<int> used;
  int seen = 0, history = 0;
};
Site sites[VIA + N];
struct Job {
  Pair edge;
  Id net;
  vector<int> touches;
  vector<Track> tracks;
  int attempts = 0;
};
vector<Job> jobs;
int current, penalty, epoch = 0;
bool hard = false;
bool conflict(int u, Id n) {
  for (int id : sites[u].used)
    if (id < 0 || jobs[id].net != n)
      return true;
  return false;
}
void touch(int u, bool hole = false) {
  Site &s = sites[u];
  if (abs(s.seen) == epoch) {
    if (!hole || s.seen < 0)
      return;
  }
  s.seen = hole ? -epoch : epoch;
  jobs[current].touches.push_back(hole ? -u - 1 : u);
  s.used.push_back(hole ? -current - 1 : current);
}
vector<int> pending;
void retract(int id) {
  Job &j = jobs[id];
  for (int a : j.touches) {
    auto &v = sites[a < 0 ? -a - 1 : a].used;
    v.erase(find(v.begin(), v.end(), a < 0 ? -id - 1 : id));
  }

  j.touches.clear();
  j.tracks.clear();
  pending.push_back(id);
}
void resolve(int u, Id n) {
  Site &s = sites[u];
  while (conflict(u, n)) {
    for (int id : s.used)
      if (id < 0 || jobs[id].net != n) {
        for (int dx = -3; dx <= 3; dx++)
          for (int dy = -3; dy <= 3; dy++)
            sites[u + dx + dy * W].history += u >= VIA ? 1700 : 440;
        retract(id < 0 ? -id - 1 : id);
        break;
      }
  }
}
void block(Track t) {
  jobs[current].tracks.push_back(t);
  bool v = t.width == 0;
  int a = t.a % N, b = t.b % N;

  int len = max(abs(sx(a) - sx(b)), abs(sy(a) - sy(b)));
  int step = len ? (b - a) / len : 0;
  double radius = v ? 3 : t.width * .05;
  for (int k = 0; k <= len; k++) {
    int i = a + step * k;
    for (int y = -8; y <= 8; y++)
      for (int x = -8; x <= 8; x++) {
        int u = i + x + y * W;
        if (u < 0 || u >= N || sx(i) + x < 0 || sx(i) + x >= W)
          continue;
        double d = sqrt(double(y * y + x * x));
        if (d < radius + 4.64)
          touch(VIA + u, v && d < 6.45);
        if (d >= radius + 4.12)
          continue;
        for (int z = (v ? 0 : sz(t.a)); z < (v ? L : sz(t.a) + 1); z++) {
          touch(BIG + z * N + u);
          if (d < radius + 2.39)
            touch(z * N + u);
        }
      }
  }
}
bool wide(int i, Id n) {
  return freeFor(grid[i].wide, n) && !conflict(BIG + i, n);
}
struct Work {
  int cost, at, g;
  bool operator<(const Work &w) const {
    return cost > w.cost || (cost == w.cost && g < w.g);
  }
};
void commit(vector<int> &path, Id n, bool fat, bool gnd) {
  for (int i = 0; i < int(path.size()); i++) {
    resolve(path[i], n);
    if ((gnd && i == int(path.size()) - 1) ||
        (i && sz(path[i]) != sz(path[i - 1])))
      resolve(VIA + path[i] % N, n);
  }
  if (gnd)
    block({path.back(), path.back(), n, 0});
  for (int i = 1, j = 0; i < int(path.size()); i = j + 1) {
    int a = path[i - 1], step = path[i] - a;
    auto width = [&](int k) {
      if (sz(path[k]) != sz(path[k - 1]))
        return 0;
      return fat && wide(path[k], n) && wide(path[k - 1], n) ? 50 : 16;
    };
    int w = width(i);
    j = i;
    if (w)
      while (j + 1 < int(path.size()) && path[j + 1] - path[j] == step &&
             width(j + 1) == w)
        j++;
    block({a, path[j], n, w});
  }
}
bool route(Pair e) {
  Pad &a = pads[e.a], &b = pads[e.b];
  Id n = a.n;
  bool gnd = n == ground, fat = power(n) || gnd;
  ++age;
  ++epoch;
  priority_queue<Work> q;
  auto push = [&](int u, int g, int prev) {
    if (visited[u] == age && g >= dista[u])
      return;
    if (!freeFor(grid[u].slim, n))
      return;
    if (conflict(u, n)) {
      if (hard)
        return;
      for (int id : sites[u].used)
        if (jobs[id].net != n && jobs[id].edge.priority <= 1)
          return;
      g += penalty;
    }
    g += sites[u].history;
    if (visited[u] == age && g >= dista[u])
      return;
    visited[u] = age;
    dista[u] = g;
    parent[u] = prev;
    int dx = abs(sx(u) - b.x), dy = abs(sy(u) - b.y);
    int h = gnd ? 0
                : (max(dx, dy) * 148 + min(dx, dy) * 61 +
                   (((1 << sz(u)) & b.mask) ? 0 : 3900));
    q.push({h + g, u, g});
  };
  for (int z = 0; z < layers; z++)
    if (a.mask & (1 << z))
      push(a.x + a.y * W + z * N, 0, -1);
  int popped = 0;
  while (!q.empty()) {
    Work w = q.top();
    q.pop();
    int i = w.at;
    if (dista[i] < w.g)
      continue;
    if (++popped > 1280000)
      break;
    int xy = i % N, z = sz(i);
    bool can = freeFor(via[xy], n);
    bool crowded = conflict(VIA + xy, n);
    if (crowded)
      for (int id : sites[VIA + xy].used)
        if (jobs[id < 0 ? -id - 1 : id].edge.priority <= 1)
          can = false;
    if (gnd ? (can && !crowded)
            : (sx(i) == b.x && sy(i) == b.y && (b.mask & (1 << z)))) {
      vector<int> path;
      for (int j = i; j != -1; j = parent[j])
        path.push_back(j);
      reverse(path.begin(), path.end());
      commit(path, n, fat, gnd);
      return true;
    }
    int last = parent[i] < 0 ? 0 : i - parent[i];
    for (int d : {1, -1, W, -W, W - 1, W + 1, 1 - W, -1 - W}) {
      int next = i + d;
      if (!freeFor(grid[next].slim, n))
        continue;
      int cost = (abs(d) == 1 || abs(d) == W) ? 100 : 141;
      if (z == 2)
        cost = cost * 13 / 10;
      if (fat && !wide(next, n))
        cost += gnd ? 30 : 165;
      if (last && abs(last) < N && last != d)
        cost += 235;
      push(next, w.g + cost, i);
    }
    if (!gnd && can && (!hard || !crowded) && abs(last) < N) {
      for (int j = 0; j < layers; j++)
        if (j != z)
          push(xy + j * N,
               w.g + (crowded ? 12 * penalty : 0) + sites[VIA + xy].history +
                   (j == 2 || z == 2 ? 5200 : 4700),
               i);
    }
  }
  return false;
}
int main(int argc, char **argv) {
  if (argc != 5) {
    cerr << "Usage: route layers passes output width_mm < board.pads\n";
    return 2;
  }
  layers = atoi(argv[1]);
  if (layers < 2 || layers > L || atoi(argv[2]) < 1)
    return 2;
  for (int i = 0; i < N; i++) {
    double d =
        min({double(sx(i)), double(sy(i)), 10.*atof(argv[4]) - sx(i), 1100. - sy(i)});
    if (d < 6.25)
      via[i] = -1;
    for (int z = 0; z < L; z++) {
      if (d < 5.6)
        grid[i + z * N].wide = -1;
      if (d < 4.0)
        grid[i + z * N].slim = -1;
    }
  }
  string s;
  while (cin >> s)
    readpad(s);
  ground = ids.at("GND");
  map<Id, vector<int>> groups;
  for (int i = 0; i < (int)pads.size(); i++)
    groups[pads[i].n].push_back(i);
  for (auto &[n, list] : groups) {
    if (n == ground) {
      for (int i : list)
        if (pads[i].mask != 7)
          edges.push_back(
              {i, i, (pads[i].ref == "U10.33" || pads[i].ref == "U10.17") ? -10. : 22., int(edges.size())});
      continue;
    }
    vector<int> tree{list[0]};
    list.erase(list.begin());
    while (!list.empty()) {
      int u = 0, v = 0;
      double best = 1e9;
      for (int i : tree)
        for (int j : list) {
          auto &a = pads[i], &b = pads[j];
          double d = hypot(a.x - b.x, a.y - b.y);
          if (d < best) {
            best = d;
            u = i;
            v = j;
          }
        }
      tree.push_back(v);
      list.erase(find(list.begin(), list.end(), v));
      double key = best;
      if (power(n))
        key = best * .59;
      // Escape the two neighbouring DAC data and select pins before closing the
      // QFN perimeter.
      if (names[n] == "DAC_CS_N" && key > 120)
        key = 17;
      if (names[n] == "CV1_N")
        key *= .55;
      if (names[n] == "SPI_CLK" || names[n] == "SPI_TX" ||
          names[n] == "RX_BUS" || names[n] == "SCK_SRC")
        key *= .53;
      if (names[n].find("U11") != string::npos ||
          names[n].find("Net-(C") == 0 || names[n] == "DAC_REF" ||
          names[n] == "ADC_REF" || names[n] == "REFCAP")
        key *= .15;
      // Reserve the DAC and comparator bypasses before general tracks and
      // escapes.
      string a = pads[u].ref, b = pads[v].ref;
      if (a > b)
        swap(a, b);
      if ((a == "C72.1" && b == "U17.3") || (a == "C73.1" && b == "U18.3") ||
          (a == "C41.1" && b == "U10.7") || (a == "C43.1" && b == "U10.16") ||
          (a == "C45.1" && b == "U10.1") || (a == "C43.1" && b == "U10.13") || (a == "C126.1" && (b == "U103.4" || b == "U103.3")) ||
          (a == "C127.1" && (b == "U104.4" || b == "U104.3")) || (a == "C128.1" && (b == "U105.4" || b == "U105.3")))
        key = .6;
      edges.push_back({u, v, key, int(edges.size())});
    }
  }
  stable_sort(edges.begin(), edges.end(),
              [](auto a, auto b) { return a.priority < b.priority; });
  for (auto &e : edges) {
    pending.push_back(jobs.size());
    jobs.push_back({e, pads[e.a].n, {}, {}, 0});
  }
  int best = 10000;
  for (int pass = 0; pass < atoi(argv[2]); pass++) {
    vector<int> todo;
    todo.swap(pending);
    hard = (pass == 0);
    penalty = min(8000, 2000 + pass * 210);
    for (int id : todo) {
      current = id;
      Job &j = jobs[id];
      ++j.attempts;
      if (!route(j.edge) &&
          !route({j.edge.b, j.edge.a, j.edge.priority, j.edge.id})) {
        if (pass)
          cerr << "blocked " << pads[j.edge.a].ref << " ";
        pending.push_back(id);
      }
    }
    cerr << "pass " << pass << " left " << pending.size() << "/"
         << edges.size();
    for (int i = 0; i < min(9, int(pending.size())); i++) {
      auto &e = jobs[pending[i]].edge;
      cerr << " " << pads[e.a].ref << "-" << pads[e.b].ref;
    }
    cerr << "\n";
    if (int(pending.size()) < best) {
      best = pending.size();
      ofstream out(argv[3]);
      out.exceptions(ios::badbit | ios::failbit);
      for (auto &j : jobs)
        for (auto t : j.tracks)
          out << names[t.n] << ' ' << sz(t.a) << ' ' << t.width << ' '
              << sx(t.a) << ' ' << sy(t.a) << ' ' << sx(t.b) << ' ' << sy(t.b)
              << '\n';
    }
    if (!best)
      break;
  }
  return best ? 1 : 0;
}
