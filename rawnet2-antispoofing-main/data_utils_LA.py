import torch
import collections
import os
import soundfile as sf
from torch.utils.data import DataLoader, Dataset
import numpy as np
from joblib import Parallel, delayed


ASVFile = collections.namedtuple('ASVFile',
    ['speaker_id', 'file_name', 'path', 'sys_id', 'key'])

class ASVDataset(Dataset):
    """ Utility class to load  train/dev datatsets """
    def __init__(self, database_path=None,protocols_path=None,transform=None, 
        is_train=True, sample_size=None, 
        is_logical=True, feature_name=None, is_eval=False,
        eval_part=0):

        track = 'LA'   
        data_root=protocols_path      
        assert feature_name is not None, 'must provide feature name'
        self.track = track
        self.is_logical = is_logical
        self.prefix = 'ASVspoof2019_{}'.format(track)
        
        v1_suffix = ''
        if is_eval and track == 'LA':
            v1_suffix='_v1'
            self.sysid_dict = {
            '-': 0,  # bonafide speech
            'A07': 1, 
            'A08': 2, 
            'A09': 3, 
            'A10': 4, 
            'A11': 5, 
            'A12': 6,
            'A13': 7, 
            'A14': 8, 
            'A15': 9, 
            'A16': 10, 
            'A17': 11, 
            'A18': 12,
            'A19': 13,
           
            
            
            
            
        }
        else:
            self.sysid_dict = {
            '-': 0,  # bonafide speech
            
            'A01': 1, 
            'A02': 2, 
            'A03': 3, 
            'A04': 4, 
            'A05': 5, 
            'A06': 6,
             
          
        }

        self.data_root_dir=database_path   
        self.is_eval = is_eval
        self.sysid_dict_inv = {v:k for k,v in self.sysid_dict.items()}
        print('sysid_dict_inv',self.sysid_dict_inv)

        self.data_root = data_root
        print('data_root',self.data_root)

        self.dset_name = 'eval' if is_eval else 'train' if is_train else 'dev'
        print('dset_name',self.dset_name)

        self.protocols_fname = 'eval.trl' if is_eval else 'train.trn' if is_train else 'dev.trl'
        print('protocols_fname',self.protocols_fname)
        
        self.protocols_dir = os.path.join(self.data_root)
        print('protocols_dir',self.protocols_dir)
        
        self.files_dir = os.path.join(self.data_root_dir, '{}_{}'.format(
            self.prefix, self.dset_name ), 'flac')
        print('files_dir',self.files_dir)

        self.protocols_fname = os.path.join(self.protocols_dir,
            'ASVspoof2019.{}.cm.{}.txt'.format(track, self.protocols_fname))
        print('protocols_file',self.protocols_fname)

        self.cache_fname = 'cache_{}_{}_{}.npy'.format(self.dset_name,track,feature_name)
        print('cache_fname',self.cache_fname)
        
        
        self.transform = transform

     
        # 按需读取数据，不再把整个数据集加载到内存
        self.files_meta = self.parse_protocols_file(self.protocols_fname)

        # 可选：只抽取部分样本，用于小规模测试
        if sample_size is not None:
            sample_size = max(
                0, min(int(sample_size), len(self.files_meta))
            )
            if sample_size < len(self.files_meta):
                rng = np.random.default_rng(1234)
                selected = rng.choice(
                    len(self.files_meta),
                    size=sample_size,
                    replace=False
                )
                self.files_meta = [
                    self.files_meta[i] for i in selected
                ]

        self.length = len(self.files_meta)


    def __len__(self):
        return self.length

    
    def __getitem__(self, idx):
        meta = self.files_meta[idx]

        # 每次只读取当前这条音频
        x, y, _ = self.read_file(meta)

        # 保留原有的补齐、张量转换等处理
        if self.transform is not None:
            x = self.transform(x)

        return x, y, meta


    def read_file(self, meta):
        
        data_x, sample_rate = sf.read(meta.path)
        data_y = meta.key
        return data_x, float(data_y), meta.sys_id

    def _parse_line(self, line):
        tokens = line.strip().split(' ')
        if self.is_eval:
            return ASVFile(speaker_id=tokens[0],
                file_name=tokens[1],
                path=os.path.join(self.files_dir, tokens[1] + '.flac'),
                sys_id=self.sysid_dict[tokens[3]],
                key=int(tokens[4] == 'bonafide'))
        return ASVFile(speaker_id=tokens[0],
            file_name=tokens[1],
            path=os.path.join(self.files_dir, tokens[1] + '.flac'),
            sys_id=self.sysid_dict[tokens[3]],
            key=int(tokens[4] == 'bonafide'))
        

   
    def parse_protocols_file(self, protocols_fname):
        lines = open(protocols_fname).readlines()
        files_meta = map(self._parse_line, lines)
        return list(files_meta)

   



