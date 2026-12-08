"""图论（设计 §4.1、§4.4）：给知识图谱用的最小工具——邻接表、最短路径、找环。不引入图数据库。"""
from collections import deque


class Graph:
    def __init__(self):
        self.adj = {}

    def add_edge(self, a, b, kind: str, **attrs):
        self.adj.setdefault(a, []).append((b, kind, attrs))
        self.adj.setdefault(b, [])

    def neighbors(self, a, kind=None):
        return [b for b, k, _ in self.adj.get(a, []) if kind is None or k == kind]

    def shortest_path(self, a, b, kind=None):
        """广度优先；返回节点列表，找不到返回 None。"""
        prev, q = {a: None}, deque([a])
        while q:
            x = q.popleft()
            if x == b:
                path = []
                while x is not None:
                    path.append(x)
                    x = prev[x]
                return path[::-1]
            for y in self.neighbors(x, kind):
                if y not in prev:
                    prev[y] = x
                    q.append(y)
        return None

    def find_cycle(self, kind=None):
        """有向环检测（如五行相生 木→火→土→金→水→木 应成一个 5 环）。返回一个环或 None。"""
        color, stack = {}, []

        def dfs(u):
            color[u] = 1
            stack.append(u)
            for v in self.neighbors(u, kind):
                if color.get(v) == 1:
                    return stack[stack.index(v):] + [v]
                if not color.get(v):
                    c = dfs(v)
                    if c:
                        return c
            color[u] = 2
            stack.pop()
            return None

        for u in list(self.adj):
            if not color.get(u):
                c = dfs(u)
                if c:
                    return c
        return None
