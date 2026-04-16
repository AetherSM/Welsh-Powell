class WelshPowell:
    """
    Welsh-Powell 图着色算法实现。
    用于体育馆场地预约系统中的冲突检测与资源分配。
    
    在预约场景中：
    - 顶点 (Vertex): 一个预约请求。
    - 边 (Edge): 如果两个预约请求的时间段重合且竞争同一类型资源，则存在一条边。
    - 颜色 (Color): 代表不同的物理场地（如羽毛球场1、羽毛球场2）。
    
    目标：用最少的场地满足所有非冲突的预约。
    """

    def __init__(self, requests):
        """
        :param requests: 列表，每个元素是一个字典，包含 {'id': int, 'start_time': datetime, 'end_time': datetime}
        """
        self.requests = requests
        self.adj_list = {req['id']: [] for req in requests}
        self._build_graph()

    def _is_overlap(self, req1, req2):
        """判断两个时间段是否重合"""
        return max(req1['start_time'], req2['start_time']) < min(req1['end_time'], req2['end_time'])

    def _build_graph(self):
        """根据预约请求的时间重叠情况构建冲突图"""
        n = len(self.requests)
        for i in range(n):
            for j in range(i + 1, n):
                if self._is_overlap(self.requests[i], self.requests[j]):
                    id_i = self.requests[i]['id']
                    id_j = self.requests[j]['id']
                    self.adj_list[id_i].append(id_j)
                    self.adj_list[id_j].append(id_i)

    def color_graph(self):
        """
        执行 Welsh-Powell 算法
        :return: 字典 {request_id: color_id}
        """
        if not self.requests:
            return {}

        # 1. 计算每个顶点的度
        degrees = {v: len(self.adj_list[v]) for v in self.adj_list}
        
        # 2. 按度数降序排序顶点
        sorted_vertices = sorted(degrees.keys(), key=lambda x: degrees[x], reverse=True)
        
        # 3. 着色过程
        colors = {} # request_id -> color_id
        current_color = 0
        
        uncolored = list(sorted_vertices)
        
        while uncolored:
            current_color += 1
            # 找到当前颜色可以着色的所有顶点
            colored_this_round = []
            
            for v in list(uncolored):
                # 如果 v 与当前这一轮已经着色的顶点都不相邻，则可以着同一颜色
                can_color = True
                for already_colored in colored_this_round:
                    if already_colored in self.adj_list[v]:
                        can_color = False
                        break
                
                if can_color:
                    colors[v] = current_color
                    colored_this_round.append(v)
                    uncolored.remove(v)
        
        return colors

# 示例使用:
# requests = [
#     {'id': 1, 'start_time': datetime(2023, 1, 1, 10, 0), 'end_time': datetime(2023, 1, 1, 12, 0)},
#     {'id': 2, 'start_time': datetime(2023, 1, 1, 11, 0), 'end_time': datetime(2023, 1, 1, 13, 0)},
#     {'id': 3, 'start_time': datetime(2023, 1, 1, 14, 0), 'end_time': datetime(2023, 1, 1, 15, 0)},
# ]
# wp = WelshPowell(requests)
# print(wp.color_graph()) # {2: 1, 1: 2, 3: 1} -> 2个颜色足以处理，ID 2和1冲突需分开，3不冲突可与2同色
