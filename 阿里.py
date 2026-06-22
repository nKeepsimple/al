import pymysql
import requests


class ALiWork:
    def __init__(self):
        self.db = pymysql.connect(host='localhost', port=3306, user='root', password='', db='py_spider')
        self.cursor = self.db.cursor()

        self.api_url = 'https://talent.taotian.com/position/search?_csrf=958d482f-2eb2-489e-8182-896653286b15'
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/144.0.0.0 Safari/537.36 Edg/144.0.0.0',
            'Referer': 'https://talent.taotian.com/campus/position-list?batchId=163&campusType=dailyInternship&lang=zh',
            'Cookie': 'XSRF-TOKEN=958d482f-2eb2-489e-8182-896653286b15; SESSION=ODQ2NzU0MTk3Q0I5RDVDQzk2ODA3OEVERjU4MjM3NkQ=; cna=Dz0OIg6n5VcBASQIgkTY+8kZ; xlly_s=1; prefered-lang=zh; tfstk=gXyiARw1h5l_UATFEEk1Ocl3NP1KCAMjRrpxkx3VT2uBHGaAfSmq-uSsWqFtnS03lVhtQNM0noZkBVkxBqW0VP0tMlzAnqrSQjNtkV3mnoalvaBRelZshj7RyTH7jtwEhqWx36HFKBOEFaBRel5ZfxEFy5e3RJij0xoZgKlFxmn2_xu2QM0Em0O27rkVxMmmbdRqbmJeT0uEuxk4ukSnD2oZ3xz4YMmjp19qr-yQLa0cSMU8IRenjf0zj_92nJv-s4rZ-K5aKcbSzluH3KuPv7nzxlQMFkH_Yzm8W9JgruwQ-DzPnwDbRSzqmyWWkAN858G3A_JUjA0Ea0yF0LuYIWEr-YxVQkDiSbytZTjzzkq4wX2d4TMiQVPxCoKlWk2gWlw3DnREIAFnZRDPFFuY9u2mm-_fKzq7dymUztbN4BdeaaX6hDSYLIOj_Dinyo9NRlDQdnJCxMA51foIXaIhxIOj_DinyMjHNFGZAcQR.; isg=BI6OVJoga37bDt9ap1eCYm8432RQD1IJqmhKe7jX_xFMGy51IJ7ZGTTNUUd3P0oh'
        }

    def recreate_table(self):
        """重新创建表，确保使用正确的字段名"""
        try:
            # 1. 先删除旧表
            drop_sql = "DROP TABLE IF EXISTS ali_work"
            self.cursor.execute(drop_sql)
            print("旧表已删除")

            # 2. 创建新表
            create_sql = """
                CREATE TABLE ali_work(
                    id INT PRIMARY KEY AUTO_INCREMENT,
                    categories VARCHAR(100),
                    work_name VARCHAR(200),
                    description TEXT
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """
            self.cursor.execute(create_sql)
            self.db.commit()
            print('新表创建成功')
        except Exception as e:
            print('重新创建表失败：', e)
            self.db.rollback()

    def get_work_info(self):
        for page in range(1, 11):
            print(f"正在获取第 {page} 页数据...")
            json_data = {"channel": "campus_group_official_site", "language": "zh", "pageSize": 10, "batchId": "163",
                         "subCategories": "", "regions": "", "customDeptCode": "", "corpCode": "", "pageIndex": page,
                         "key": "", "categoryType": "talentPlan"}
            try:
                response = requests.post(self.api_url, headers=self.headers, json=json_data, timeout=10)
                response_data = response.json()

                # 检查数据是否存在
                if 'content' in response_data and 'datas' in response_data['content']:
                    datas = response_data['content']['datas']
                    if datas:  # 确保有数据
                        yield datas
                    else:
                        print(f"第 {page} 页没有数据")
                        yield []  # 返回空列表
                else:
                    print(f"第 {page} 页响应格式异常")
                    yield []  # 返回空列表

            except Exception as e:
                print(f"第 {page} 页请求失败: {e}")
                yield []  # 返回空列表

    def parse_work_info(self, response_generator):
        total_count = 0
        for work_info_list in response_generator:
            # 检查是否为空
            if not work_info_list:  # 处理空列表
                continue

            for work_info in work_info_list:
                try:
                    item = dict()
                    # 安全地获取字段
                    categories = work_info.get('categories', [])
                    item['categories'] = categories[0] if categories else '空'
                    item['work_name'] = work_info.get('name', '')
                    item['description'] = work_info.get('description', '')

                    # 截断过长的职位名称
                    work_name = item['work_name'][:200] if len(item['work_name']) > 200 else item['work_name']

                    self.save_work_info(0, item['categories'], work_name, item['description'])
                    total_count += 1

                except Exception as e:
                    print(f"解析数据失败: {e}")
                    continue

        print(f"总共保存了 {total_count} 条数据")

    def save_work_info(self, *args):
        sql = """
            INSERT INTO ali_work(id, categories, work_name, description) 
            VALUES (%s,%s,%s,%s);
        """

        try:
            self.cursor.execute(sql, args)
            self.db.commit()
            print(f'数据插入成功: {args[2][:30]}...')  # 显示部分职位名
        except Exception as e:
            print(f'数据插入失败: {e}')
            self.db.rollback()

    def main(self):
        # 使用 recreate_table 代替 create_table
        self.recreate_table()
        ali_work_generator = self.get_work_info()
        self.parse_work_info(ali_work_generator)

        # 显示结果统计
        try:
            self.cursor.execute("SELECT COUNT(*) FROM ali_work")
            count = self.cursor.fetchone()[0]
            print(f"\n数据库中共有 {count} 条记录")
        except Exception as e:
            print(f"查询记录数失败: {e}")


if __name__ == '__main__':
    ali_work = ALiWork()
    ali_work.main()