from math import isfinite
from numbers import Real

from .base_method import BaseMethod



class TemporalSplit(BaseMethod):
    split_name = "temporal"
    def __init__(self, data, test_size: float = 0.2, seed: int = 42, rating_threshold: float = 4.0, fmt="UIRT", exclude_unknowns=True, verbose=False):
        
        if fmt!="UIRT":
            raise ValueError("fmt must be 'UIRT' for TemporalSplit")
        super().__init__(data=data, fmt=fmt, rating_threshold=rating_threshold, seed=seed, exclude_unknowns=exclude_unknowns, verbose=verbose)
        
        if isinstance(test_size, bool) or not isinstance(test_size, Real) or not isfinite(test_size) or not 0 < test_size < 1:
            raise ValueError("test_size must be a finite number between 0 and 1")

        if isinstance(seed, bool) or not isinstance(seed, int):
            raise ValueError("seed must be an integer")

        self._test_size = float(test_size)
        self._seed = seed
        train, test = self.split(data)
        self.build(train, test)

    def split(self, interactions):
        """Chia tương tác của từng người dùng theo thời gian, giữ thứ tự gốc ở đầu ra."""
        interactions = list(interactions)
        group={}
        self._validate_records(interactions,n_fields=4)

        for idx,row in enumerate(interactions):
            user_id= row[0]
            if user_id not in group:
                group[user_id] = []
            group[user_id].append((row,idx))
            
        train=[]
        test=[]
        test_idx=set()
        for user in group.values():
            n=len(user)
            if n==1:
                continue
            n_test=min(n-1,max(1,int(n*self._test_size)))
            sorted_user=sorted(user,key=lambda x:x[0][3])
            test_idx.update(x[1] for x in sorted_user[-n_test:])
        for idx,row in enumerate(interactions):
            if idx in test_idx:
                test.append(row)
            else: 
                train.append(row)
            
        if not test:
            raise ValueError("No test interactions produced; each user needs at least two interactions")
        return train,test
       