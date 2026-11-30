import sys
import atexit
import time
import json
import csv
import os
import re
import html
import uuid
import copy
import base64
import hashlib
import difflib
import shutil
import shlex
import mimetypes
import urllib.parse
import webbrowser
import subprocess
import threading
import winreg
import ctypes
from ctypes import wintypes
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from datetime import datetime, timezone, timedelta
import requests
import psutil
import win32gui
import win32con
import win32api
import win32process
import webview
from webview.dom import DOMEventHandler

APP_VERSION = "2.7.0"

# ==========================================
# 1. PORTABLE FOLDER PATHS (Works for .py and .exe)
# ==========================================
if getattr(sys, "frozen", False):
    APP_DIR = os.path.dirname(sys.executable)
else:
    APP_DIR = os.path.dirname(os.path.abspath(__file__))

DATA_FILE = os.path.join(APP_DIR, "chronoplay_pc_data.json")
CONFIG_FILE = os.path.join(APP_DIR, "chronoplay_executables.json")
META_CACHE_FILE = os.path.join(APP_DIR, "chronoplay_meta_cache.json")
VAULT_DIR = os.path.join(APP_DIR, "config_vault")
ASSETS_DIR = os.path.join(APP_DIR, "game_assets")
FONTS_DIR = os.path.join(APP_DIR, "custom_fonts")
USER_CFG_DIR = os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "ChronoPlay")
CREDENTIALS_FILE = os.path.join(USER_CFG_DIR, "api_credentials.json")
os.makedirs(VAULT_DIR, exist_ok=True)
os.makedirs(ASSETS_DIR, exist_ok=True)
os.makedirs(FONTS_DIR, exist_ok=True)

def _resource_path(filename):
    base = getattr(sys, "_MEIPASS", APP_DIR)
    p = os.path.join(base, filename)
    return p if os.path.isfile(p) else os.path.join(APP_DIR, filename)

APP_ICON_ICO = _resource_path("chronoplay.ico")
APP_ICON_PNG = _resource_path("chronoplay.png")
_FALLBACK_ICON_B64 = "iVBORw0KGgoAAAANSUhEUgAAAGAAAABgCAYAAADimHc4AAAAAXNSR0IArs4c6QAAAARnQU1BAACxjwv8YQUAAAAJcEhZcwAADsMAAA7DAcdvqGQAAEv8SURBVHhetb1ZjGNZmt8XlUus3Pd9ZyyMYESQQTIYwS32fd/3LfesrFwq18qszFqzsrKyMiurqpfpnu7pZXqmZ6a7NTNqSYAgCIYf/CjAsuQXPRmyIECwDduSYQO2pZ9xziUjGczI7pZkEfhA8vLeS97//5xvv4dVVf+Zj1AoVKO1Bvu1luCc2hx4rLEEf6Mx+X+jMYnn10VdJnKb2F8e8/p+GqP/NzqjONdxUr6//zfqMjl+P+W93McY/I3aWLn/0e/XmYrfXdzv8HyW4G+05sCnWnvjnNHR1FRVqDpVicl/8YfBEHbqzOEdjSn4K7Up8K80xgBqQxCVPohKF6BBKySoiC5IvV55PtymFfuFpMjtOuV96fXhNq0flTZAva5SgkURxwSkqOT5xff65fuj+4nzKfvVv/F8oaIo+4vzie+W5ywdK0Rcoz6I2hhCbQj8Xxpj8F9ozMGXOpuvUFX1X5gMvT7o1lgCz9SmwP+iNoRo0ASpU/moq/dSW5TqBh81Ze9rGsQ25Vluq/PKz2safNTWvzpWvFe2lY4tvfbJ45VzFF+rjm4T+9XJ/ZXXyne+2keI/Ex+t7Jd7FP6zlf7lt6Xvl/5TO53+DtK1+ehtsFLvcqvDCiFlH+it4bXqqqqTlZi95/90JmD2xpT4H9WGQTo/iKIry6iRuUtinj9ZimB99r2Y7bVNviok+d+s5T2Ec+Vnx3Zr0Ts79lPnKskb9pXbD8cYCUcxCBQ+xUiTIF/pLP42ysx/E96CHWjtYT+SmUIU19xIfIHih8gf9hRAMsBrVX5qVX7qSmXYy6sdMybSBJE1zV4j4JUuU+FyH0EOGWgVp67ROKhFPcvXWPldxwSUEGQnCH1XhokEf5/p7WEb1bi+R/1UNnCLWpT4J8LfSwZFtOy4kcdXoy6CJx8rQBekjpNQEqteNYGqNEWX4ttxX0qgSupgiMXXhqh5YBWHlfcT0olsG8Y1a/tJ8Ct3Kdy/yIB1cfM+pLqFDZFYwr/idHY5KjE9vc+NBb/htoU+j/FtKqpK474Yy5WiPgRhz9EAFoCVysAD1JXNF71+tARkZ8JkeS8Ikyc57Q8p7jY4qwoPpd+R0kqf0tpn8MRXL5vSfcfs+8RQo8jqWx/SWLZDKncV4pUSx6JhdoY+mcmT7O9EuM3PtSmQFhjDP37OrVQMcLYFEE+Ri0oBq344wSIEvSiZ6EP0WAsijlMg7lRisrUSIMQYyMNQrUJMsoIET+6RiNUVRGMMmNa+f3HiTJCy9Vj8beWZmiZVM6QynNVSuUsehMBh4On3i0Hlcro/+8KhcLv95IMrrBTbQr+s3oxGkv6XlWcksI7qBh5JVAOR7wA3hBCZVQAV5mbUFmaabAqorK1SJGvLc2ozM2oTE1HyaiYFaXveSMBJRDKRuYRoA6fy2ZA8bWiy0vy+rkPZ0RxdlTOrNI+pVlRGjDSJpbOKVSmRpAQeFGJ92sPEYQInV9bp7hZlSPkUEeW3LuSrpfgh6g3hFHJUd5EgwDYHkHtaEXtbEPlbEXtakPlbpWvpYjPBSmSjAoixO94k404HGVH3eA3yWvXUCLpGH0vz10k6HCfN5yjtH/lfkfIlJ95pFbQWsLzlZgfPnSW0Jbw75UTKVPo2C+WBBS/+MjIDyuqxdqEyhZRAHdHUXva0fg6DkUtxFsUT7uyjyDIHlFmRjkRggRhtIWRF6TXuTld6+JUrZNTNU5O1zipqXFRU+tWBs0x4L+JCPleXOcxBAg5HPFvOr5sVpZmXflnh2SKZ+my+qjT+f+1xxPVV2JfZXQ3OdSG4P8qAqvf96OFyJOrhd5XwG8QgZkATYxkRwS1K4ra247a34EmGEcdjKMJxFCHYmjCXWhDcTRCgjE0/k6FDHdUmRXWFmoNQapVHk7XOzld75Y2od7QiMbais7Zgd7Vic7RidbShlrfRF2DX5Jx4qSVt94yyWfxXgZMxxBRfm0lY1pSQ4pKKaql8v2L+5WOKcUAled8bd+S8a7zyhhKpQ/8ohJ/oXqeioiu9IMrAa8UyXrR6Ap1IQ2rVDmtqMSIFqM9EKPeG6Uu0Ik+VsDSM4oh1kd9KI6qMYEukkbTkkLTlEQdjFHnjFBrbUbt7cTaXiBQWKB94Typ/bvkr3zK4I1njL77FeM3vmb8+jeMX33J+NsvmLj0JeNnPmd460PyszeI53fwR4bRW6KShKoTZk6eslFT537tOirlMAY45rM3yXEq8HDQCmeg3N7UeWnQ+P79kUCtweK3qgyB/60UypeP+GNHv3gu+fciZyIMrqVJ0eeuNmU0BzqpcUfwDM+Sf/SYkaffMvzkJUOfvyT78FO80+vUR9KoIinqw3G07Vk8E2vELtwhd+8p/Y++pf/9b8jdek768mOSBx+Q2HxAfOUenYt3iM3fIj57i8TsLVKzd+mde0Df8oeMbjxhZv8rli58y+LZb5hY+5hU/gCnL8PpWg9Vbxk5XeN4lbo4TDsUARJ6X2BQ56W61snJahtVpy1UnTa/klNm3jpl4US1jeo61+FxR85TJooxLr0XWPpRGXyvZoHaEtoSySbBTomAypNUqp8SAQ0iCWdqRGVrRi10vgA/GKPW00rbwSVGnr6kbeUi7vwyzp45vP2rxM7cZvjL75C68wjv/CadV+7R99m3DDz9IekHz+m4+JDWnbu0bt2mfesOnUI27xBbv0d85S6xpdvEF28Rn79N1+wtktO3SU7epnviNt1jt+gefpfu4RtkRu8wPPsxC1svWTv4I+bXnpBM76I3RuWsOFXjOHKNAswT1VaqTpo4UW1HrWnCZcvQ6p8kFdki33GGXPSAnpYt2gOzeG29NKiCVJ22cbpWqLvj7UX5NsUg+6jTev+N1uORtuCExhD8u/VCnbxh9FeSoaifou43hlEJo+uIoPK0KarEG6V57YDRJ99g7hzB2DKAo2sKR2oGe2oGc2wca/cUsfO3mPvpn7P4y78lfu8pkXN3aTt3j+iFB7Sff0jn+Qd0Htwntn+P2O57xHbuE995n8T2+6S2HtK9+Yju9ffpXnpAavYeqck7pMZukR67KcHPjdwlM3Sb3v53yQ7cZmz6Eza2v8f27ncY6L+KyRyn6qSRt06ZqDphor4+SMA7SD5xkbXRp7y9/Avubv6Wext/y9W5P2Nv8BuWez9lLfsZO31fcmboG84Mfc1o4ipmQ5yqassRu/EadiWDLV6L2MAcWqqKRCLVKr3/34hpUTrgdxEgGVQL78evpG2Fy2lvkq6l2teOOtSJtjPH2PPv4RvcwNw6gjM1g7N7Bkd6DkfPPI7sPI7MPJbUNJ6RDXrvPWbyj35G5tOvab/yiPZLD4hf+5je+8/o+/g7DD7+PsOffp+hD7/D4MOvGXzwkqF7Lxm5+5Kxe98wcfc7TN75HpM3v8fk298ydvCcweVPyY/fJzt4l9zwHfpG79E3fJdC/22GRh6wtPScrdVv6UmdIeAdIJO8wPL4F2xOfcXswCMKiUsk2jaJtayRbN1mKHGF1f7HbA++ZCJ+l4G2txmP3WAh+T7nB7/DpfEf0ugZpeqUUcGppN4qjLTEU+AqjLHW+02VKKY06Pz/dzljleCXk6AQ4Kde5N1FwCV1fwsqd5vU+/WBDvzzWxQ+/BJj2yjOpAB/Fmd6VoLvzCzgzC/gLCzj7l+Vz9bsPMG5AwofPmP8uz9h+JsfMfDl9+j75CtS196naXkf98AM1q5+9C1ptMGuQ69J62pH741hCffgiY0Q6VunZ+k64+c/Z+n6D1h9+4fMbH7J4ORDBofuMjh8l4HBu+TzNxnou8fa7NfcOPsb1qa/xGCM8dbpSp1vUuSUifoGL+2hWc6Of1fOgInYTaa6bjPRcYOFrgdcGPo+fnte7v+ax3QYBCoittVrPP+0Sm0KTYkixXHAl2+T74u+v/B+ZJHDFKbB1oTKGUHljUq3si7QQcveJdLXPsLcOibBd0jw53BmF3HmlnDml3D1reAeWMU9tI5raA1H3yLWvkWiZ28y+8e/YPDpNxjyE5z0tlEbbKch1IkqGEcVjKHytkvC6+0t1FkaqTMGqdF6Od3g4mSNTerxarUXsydJW3aN8Z2P2Lz+I9bP/5DxqY/oL9xhsP89hvrvM5y/y9TAB+zNf5fp/nvoda1yFNc0KIHooYta7+V0nfCoDBj1nZyb+iO2Cs+YjN9iOn6H8fYbLHa9z3bhGSpVkOp61yEB5SQoObPSQPb+qyq1MfC4XgRTFbqrUvWI96UwXrqeQv2YwtL4qlytir/flKAuFCOyf4nUO4+wRMdwpsTon8PZM487u4irsIyzsCJHv3twTRLgHlnHM7aJd3IHx+gG7qk9uu98ysiX3yd6cAV1PEt9azfaWA5ttBdNcxJ1KI7a3y7tjogd6m0t1FsaURUDOJGPEvGD4q3YMbjiJAYOWD74lq39HzI9+SnD/feZGHjIROE+o5m7rI08Y3/6WyLBaUmCOP6Ii9ngkd5T1SkLbkeBt2d+wnTiLlPxO0zH7jLRdo2LA9+jJ7ItZ5HiaR3FU8ZPh2rI92+rVAb/35cG+A0EVDJ4SIAozQnfXxBQVD/apiR14ThN2+fpunwfS3QUlwA/PY+zdwF3bgl3YRlX/wqegRL4G3jGN/FNbOOd2sU3e4B35gDn6DbBlUv0f/yS8Wffp3HzAg3xAqr2DNqODJrWbjSNCTQBEcQpM0K4wTLvdJjoK6YzNH5O1TmkC1qv8RFLb3Nw7kec2/sTZoY+Yiz3HuO5Bwz33GYu9yGX539KofOsJE/xbo7qcQFg1SkDY+nbbBZeMBW7zWz8PWY6b7OT+YKNwlNO1bgVl/aINlHwkymUeqWaVtWg9/9GpJwrjYXCeDHIkAS8Cq2F+ykTbpZGGuwtqD1RGe2KCFfVmCR5/yPiF997RUDPPK7MgnRFherx9K/iGVzDM7yhjPyJbXzTO/im9/DP7hOYP0tg4RyBuXP45y7Q9c5HzH/7c0Y+/Qb3xBr1rUnUbd3KbIikUIe70PhjaDzth/klGRQKIkSErhdZVpEi91Nd76bqpBm1vpXBwRtc2PtTVsa/ZDxzj6ns+0xl3mOm5wGXZn7EWPcNTlbbZTBXGs0SyHqvJKDFP83ZkT9mKnaX+cQDFuIPWEt+zIWxH6DRtHC6zlU2kEXOScksl1SaMMQKASrhAZXNgEoCiq8Pk2+HBAj3s+Uw5VDfGCdy7h0Gv//HdJ67jaV97JX6ySzizi/hFrpfEDC0jmdkE+/YFr5JAf4Ovpl9/HNnCM6fJ7RwifDyZRrX3iG8eoWm9Rvk33vO7Lc/p+fdRxgzI9S1JNFGM+jaetE2daMOdaH2xY6kNBpkXulVcq9O1LE1AQmOcEFdnhwbCy85s/THzOQeMpt9n5me+0wm73Fh7PvMZe5TW+PmVK3riDo6WWPBYU1zbuzHzMbvs5h8xFLiEctdH3B5/MeYjTEZ8JXsiKJJXuErpZyA10Z/pRSL4aUATBCglv5/KypXG/X+DtrOv0P01n06HnxE/NI9SUBpBkj9LwgQ4Av1M7yBe1QZ/VL1TO/imznAP3eW4MJ5QkuXisBfp2XzBpHtmzRv3qD94D7Dn/yQ2Rc/pePgOpquPhpau9FFM2gjabThpDIbxaBwidmgZFpfS3erlWrcW9VWOavH+u9wZe0XLOY/YiZ9n5n0A6nfr0z8iKX8B5yudVNd65b1keoGDydr7FhNCc5P/gnziYcsdX/ASuoDVroecWnkR1iMcU7Vlgg4JiYoqvdjCTiqt0o2oCwCFjZApJ0tTTTYI9TZW2g9d5WuB59gX94l9vATui7ewyoJmMfVs4CraIAP1Y/Q/WNbhwT4Z/YJCPDnLxBaFKP/bZrXrtK8oYDftnub9oP36DjzgLade6SvfM78l79k5vMf0bR4hoZoD6q2tEJEc0pJ+PljSrZVZFpFytvUdGikhROhqKUApxvcMohKdWxzdeXPWM4/Zi59n8WeR8yn7nN98qdMpm5JV1REy9X1HpmicNozXJr9U+bF6O/+iJXUh6x2fcD50R9g0EWPtR+HmMqUxBsIKAe+BP6xBJgbqdYHCC3tkvzgCe6N87g3zxF/+CldF+5i7RjD1TOHSxjgrGKA5QwoEuAt6n+FgAMCc+cJzl0gvHiZppUrtKxfo2XrBq07t4ju3ZFRcfzsI5LnPiR55mMSux8zfPO7bH71K8YfvsQ5vEhtSxJVWwptq1BLKTTBLjS+TrQiOyuytJYiEeU1B5nu9kuVFAnPcG35z9jse8piz/uspB+x1PUeV0d+RKZ5Xep+oVLeOm2lMTDJlYU/Zy75viRgOfUhG6nPODPyfcUVLeWJ3iCiyaGqQR88QsBxo1/IYQAhCRDp5zC1ajf27Bjx+x/iXjnAu3ke1+5Fuj54TPzCXSwlAoT+zy3hKREg9P+oYoCF9+MTBMweSPBD8xcJL719SEDr1rtEd27TsXeP2MH7JM58SOrsx6TPPabn7Gek9z8ls/8Zs/d/yvbzX5O7/Ah99zC1zV1ohW1o6UEXTqL1C7XUgUYkC20R1KJSZ2yUA0naBpEJFiScMhEJTnFz5S/YLnzOSvcHLCcfsBy7zzsjP6TVN8HJWofMF6U69rg093NmU0IFfcRS6gP2ci/ZHPhS5plkObdSk5QPcsUGvCKgcofDbbJDQei+VwSIdIQ23EXnu+/hnt/GNb+NZ+s83nPv0PfdH0gjLFWQ9IAEAYtyBngGVvFKAjal+ylmgH9ql8DMAcHZC4QXLtEo1M/KO7SuX6dt6ybtO3eI7d0nvv8+yYMP6T74mPSZx2TOPCF35gn5g8/Jbj6hb/cFqw//gu3Hf0Fi813UnXnqW7rRt2bQNYkIOoHGF0Pj7kTtiMrZoC6fDbIe7aeq2kx78wI3F/6M9fTHrCQfsRJ7wJnuJxz0PaOmQRBlZmbgY/bGvs9890OW0h8x3/WQi6M/ZjT97mFK4k24SrsgCFdUkNjhKFul51cElLwg4Yb6qNMHaTt7Bf/meexjK3gWd3GvnyX+4WMKz74mdk6ooHHcgoDeBTwiBihGv56hNbxCBY1u4RvfxT+5T3D6DMG584QXLtO0eIWWlatE1gQBt+jYuUts9z5dew9J7n9Iev9jeg8ekz14Qn7/Kfn9L+jb+5KB7S/pX3nK5MH3OPPx37L56Ke0TB/Q0NqDqrkbfXMvunAKbaALrTeGxtmO2taKWtalhW1oPFRJgoSe6C7XJn7MeuIRW8mPONv9hHx4hxOnrTRomji/9FOWcp8z3/OIpZ6PmOt6n+tzf0lb4zxvVZsPsStV1iqJeOUFiVFdVv8tB7/0vtRNIIOaWjueoXlaL9/COrKEe2YLx+wmbTfuEd6/SNPOJbrffoitnICsUEEKAd7BdXzDm/hGdyQBgSIBodnzhOcvKQQsX6V19QbRjVvENu/StX2fxM5Duvc+pHfvE7L7j8nvPaGw95S+3WcM7r5geOcrRre+Ynj1BaOLL1i/+HOufPr3mL/+De7sHLWhmLQL+sY0ukASrTeOxtWBxt6GxtKK2tSi1DZ0IWo0PqpqLIx33+D66A/ZTX3EmfRjnMYUVVUqmsOTvL3+l0ynHzLf+wGLPR+y1vsZVxb/FJ0+It1ckXZWckCvsCwn4c0ESCt9VA2VkknCsGjcHUQv38IxsYJjYh3H9CbBgyt0XL1FbWOclt0iAZ0KAe4yAjx9a3gG1vENbeIf2SYwViRg6gzhmXM0zl2ieeEyLUvv0LbyLh2rt2UdILFxn+TW+3Rvf0hm5xNyu48p7H5O385TBnafMbzzgpGtrxjb/Irx9ZdMrn3DxMJXTC9+zcGVv+DSB39L/94jjJ0D1AW70DX2oA+l0fkSaN2daB3taCUJzYpt0IU4rXJTpw5ybuQl7/Z/n6m2K1SLVMQJLVPDH7I9+V1met5nIfMR86n3uTTxIxYGP5H2QcGuFHhVqJ/jCXjFTKm5trLUJrafqnYQmN/Cv3oG68Asjsl1XEv7JB58grlnhJpgBy1bF0hcuI+1SICwAyIO8ORX8BTW8PZv4BvcxD+8TWB0l+DEHqGJs4SmztM4e5Hm+ctEFq/QtnidjuVbxFbvkli7T2rjIemtD+nd+pjc9qf0bX/OwPYzhra/ZGTrxSH4U2vfML36DTMr32Fu6Vump1+wNP9d3r7+N1x88GtSc9dQN2dQB5LoQ93o/Al0nhg6Rwcaa1uRBMUunGiwE3QNcnfiT2l2jkrVZLIkOLf1S6ayHzCTeVgk4BE3V39NU3CCt06ZX4F8DI7HEnDkw+OMhgD/tANdqIuWg2tYstM4hhexj6zQdvU9gqsH1ItsZVs3zZvn6Tpz75UNKEbC3twy3sIanr4NfANFAkZ2CIzvEho/Q3jyPE3TF2icukDL1GUis2/TvnCD+NJtEiv3Sa0+JL3+Ab3rH5HbfEzf5ucMbjxjeONLRjdeML7+FZNrL5la+Ybpla+ZW/6WhaXvsLTwLUvTXzM/+pzdlR9z9/4/4ODmz2jp26XBn0Dj70LvT6J3d8mCv87ahsYUQWVslt6eyGC2B6fQ6lpkIm54+B4Hqz9hNH2XmewjZnsfsTP4NQdzP+R0jUt2bhyCfIzqOYaA0jT5XT02Hk6dthOa28IzvYW1dwLHwAKexT2pjtSNKTStaVTtvbRsXSJ+cBtLdARX91xRDS3hya3gya8WZ8EmvsHt4izYIzh2QHjinCSifeUWAzdeMnD1JV2r92ifuU7Xwnsklh+QXnlEZvVjcmuf0L/2hIG1Lxhee8bY6peMr75gavWlBH925Vvml7/D4uK3LM9/RxKwMf899lZ+zPrIC97e+XPu3P2HzB18hbNjjDpHm7QJBk8CvSOG3tqBxtSK2tAkbcIplUsm9AyWdi5f+CsmBz5iIveAmeyHTKXuc2Pt1yTbd6g68cr7+d3iKU/GKQRIpl7bUZHTp+1oPTGaty9jTo/hyM9g65sncukm9sw49a42NO29qDsyRLYukdi/jblNqYa5u+fx9Czhzizjza3KWSDV0MA2vsEdAsN7BEf3CY0e0Dx9icF3nuOPTxPp22TsxncYuPINXQv3iM/dIb30kOzyR+SXP6Fv+QmDK58zsvIF4yvPmFh5zvTKS2aWXzK39A0Li9+ytPgti9Mv2V7/E67e+i0Xrv45lw5+yXr/M3aGv+Gd7b/gytXf0D93D32wh3prq0xdGx1x9JZ2dKY2NMZmVPqQdC2HRm6zu/4TBnvvMJF/yGTvI9YGn3Nh9Wey2F4rUtjHjPaS1JT1Lh2dAeVuaMVB4v2pUzZ8Q0v4prcwp0axZafxzu7QuHOROhHmB2IyKSbSxYKA5O4dhYDkLO7uBdw9S3hKBOTX8RU28PVvKQQM7RIc2ScwtEfn2h26N+5SVWWg6i0zanM7qbmrTN78PoX9L0jO3KN3/iH5pU/oW/qMoeXPGVl+yvjSMyaWnjO99IKZxa+YX/qahcVvmJ/+ioPdn/Pex/+YUMsQan0j167/lp3Rb9kZ+prN7BccDH7N7TO/4eLlX9A9cAGtqwu1pRWjrRO9pQOtqYUalQebJ83Z83/JYO49RvP3mcg/Yjz9Ptd3/w7d8X1OnLTQ0BCQI7v+d6iekhydAb+jgam61iUjxqbV81h6JrD0jGPpnaT54CrW9Ah15kY0oS50rb2oo71ENi+R3LmDRdSDE7O4Ugu404tyFngyK3hy6/jyG/j7tvD3bxMc2CE4tEdgcJfOlVt0r97ixGm71L2i+62qSo/Zl6Jv92MW7vyMga1n9E4/pG/+EwYWP2Nk8XPGFp8xsfiMqYUXzC58xfzCS+amnrG783PufPiPCLdOUFV1ksLoNd65+HfYGHzO9vDX7A6+ZLfwnK30Ey6O/RH3L/+W7e3v0tg2K70inSWC2tgsm8TWdr9mYfkb8j23GM4/YKT3PTYnv+Hizk9Q1zeiVgVQq0IyDdFQRkIlnkJkv6iSiji+HlBuvU+ftGEWjVLze5jjQ1jS4ziGlmjePk+9rIi1yVRwiYCWjYskNm9jjYzh6prFmZzDnS6S0LuMN7sqCfAVNiUJwf4dQoN7hPp36Fx6l9TKLU4KAmTw5+F0g0eOrhOnHYRTC8xc/T4L137CwMJjClMfMjL3hLG5p4zPf8HU/JfMzr9gZvILdnd/xrX7v8UT6qeqqprG6Az3H/5XbI59w9bQS3aGv2Zv6Gv2+r5iL/+c3d6n7KSecH74B9za+xu6k3ucbnByotZGd36fd27/DbncHfrz9xjK3mOw5y7vXvgt3R27NNT40Gtb0Goa0ajDaNQBVKqAJKI81X8E48p09JssdvVpB77hFRyFeUxdI5iS44SXz+Lun6VGF5D1AJl9FCoomqFl/SLJ9ZvYIiO4YjO4EnO4uhfwFGeBT5KwhlfMAkFCYZtQ3w6BwjadCzdILd/iVLUgQEn9SiKKDbOin6dWHSA2fIbld3/C4oUfMTTzCcOTjxmffcrU7FMmxh+zu/9zrj74uzh8eaqqGlDpGrn23t9yfu1nbAy+YHvka3YGX7Lf/xX7hRfs5Z6zm/2SnZ4v2I0/YTX+AVZrghPVJvTWKJdu/5qRqU/Ji3py33vkUzfYWvwRKzPPcOm7sepjGLVt6LURdJomtIIEVUj2DSkkvD4Tygg4PvoVUlPjlj2ZwZldzF3DWLpGMacnad68iC7QRa25sUhAAl1rBrUgYPUCibWbWJtHcHXO4OqawyVmQZEEb88S3t5VfNl1/LkNAvktQoVtAvlNOuav071yS+k6a3C/3pbe4JN5dqGWdLZOBlYfsnPnL5jb+R7DE58yOvIx6zs/5vytX2Pz9MgypLAlSzvPuHb5b1kZ+ILt0ZfKDBDqp++FMvqzX7Ld+wW7Pc84m/mSkH2AqhqTLEvObT9lbvO79GbepX/gHn25O0yNfsqVC7/CY80RsOTwmHsx6zox6doxaFrRqZslCWr1m9SR53fEASVpULwfQyiFb2ITY3s/5vgwjr4FgvPb1Ii7XkRHnCeKLpgsqqAMkZXzJJdvYGkaxtUxjTs+izsxjzs5r5DQvYw3vYKvdw1/Zp1AbpNgbotQbpO2ictkNu8r2UThTwvwizpT6a/0HHYXCJJEQ5WzucDMmRcc3Pgrzlz5FbvXf4He3CZdwqq3DCRyB9y+9w9ZHvyC9ZHnbA49Z3PgOdv9z9kpPGcn/yU72ads93zO+dzX9IS3OCEqZlVGeoYvsXPtlyR6rpLP36bQd5d87hZvX/01/ZkrWDUxmhyDhO0DOAxdciaYte0YNW3oNOUkKMa5nISjkfAxfY3iQoXvb0+O4epbxBjtw9Q5iG9qC0duUt640SA8IE87upBotu1F3ZYhsnSB5OJ1rI3DuNqncHfO4I7P4+lawJNcxJtcxpsqJ2GDYHaTUHaTYHaLgXNPMHmSnDplP3bqlmaFcnupqPEaOFntJJ7dZ/nctxgcCd46aZQpAas7wbX7f4/1yW9YHnzK2vAzNga+ZLP/GVt9z9jOf8F27imbmSecyTxntPWyJLeqykQwOs6VT39Lz8Ad0tmbZPK36e6+wubuj3nv2j+gzT6F15AmZOunzTWB19SDy5jEqotj1nZgkCQo6kitDiFuelEcnmMIKI20IwSIi61x4RE9O8kJTNEBTB2DBOf2MTSlZWJOEKB2t6MLKgRoolkiCxdIzl/HFh7GFZ3G3TGDp3MOT2xBkuDtWsKbWMaXXMbXvYI/vU6wZ51Q7yb+7nWS87fo23jAqRqPvD/tVV5deX5FgOgFUog4Ve+R9qHqpJVTtW5O13lkTXbz4g/ZW/0T5voeszL0BasDT1nr/4KNvi/YLDxlM6uAv5d5zmz8DiqRaj5hkJHwxU9/xejyZyRz79BbuEV39zuMTD5m+9JPybbtcFB4zkTHNUKWAhHHCCFLHz5zLy6DQoJJK9RRBJ26Ea06iEp9dBYcIUBcZCUBtbVu6rQhvMNrmKODmNsGMcVHCMzsSuBFwkoUvkVGsUSAti1L6/x5kjPXJAHutmk80Vk87bO4BQnxebzxRUmCr2sJf3KFQGqVYPcqofQG4Z4tgql1Rs8/p2NgV6oBcZ+VcpODR2YZhVssbtIQIsJ+cWuosA3CWzpVfC/0/tD8PS5c+CumMx+y2P+E5b7PWSl8zmrhCev5J6xln7Ce+Yyd7Besdn8iVUfVST0nT5tZevcb5i58j1jv2/QOvEtP7ga5vjucu/sb3IGc9KpMuk42eh5zru85E9F3CJryeI09+E0ZnIYkFmETpGFuRqcJoZYEvLIFInB7zQYcVuzFRVW7UNui+AbXMTX3YWrtx5qawDeyWrxhIiTvaNG42tEFEuhaetG2ZonMniM59Q62wBDu1qkiCTOSBG+HMhMECZKAxDKB5ArB1Aqh1Drh7i0auzdpzpxh6uJLHKGsDMrq9U1YYqNyIJgaMxiCaYz+NCZfL2Z/Aa2xndPi7pkGD1VVOpo7Z3jnzm+ZyX/CXP4TFgqfsph/zFL+M5azj1nNfMpy7ydsZJ6w2fsErzVLVbVJGvfB/Ycs3foJ0fQFUn03SBeu0529zqX3/5pE3w5VVWpZFfOa+ojaV8iHz3Ou72vO5b4k6VnEre/GY0xj13dJUg3aFnTSPRUxwqsZUH+EgGLd94gKOu1A70vi6VvB0JjH1FLA2TuLKz8nu8aUwrxCgChyGFoyaNtytE6fIzFxVRLgapnCFZnG0zqDNzqDV5DQPo+vcwF/bJFAfIlg1zKhxAqh5Brh1AZN3Zs0dq3T0X+ZybNP0JpaOXnSgS6cxT2yhquwiDMzhzM5hSs+hTXcT50qJNWOAFDcMbN98acsjX/JVOYD5nIfM58V8pF8Xuz9hKWej1nteSwJCDmGqRIGvcpIault1j7+JW29F4jn3yZZuEY8fZn9O79kau8TqqpEW7sNuz5JwrNNp2uNFus8zZZZJtvucH3wx/QGNnHoEriMKay6Toy6VvSaJoUAMQtkitpHvSqgECDviDyGgGrhATX24souYAjlMDbmceUWsCXHZF1AZAolAc4oWn8XBlFxas3ROnWOxNgV7L4h3E2TeJqn8LQoJHjaZvFG5/C1z+PvWCDQuUgwViJhlXByncbkBs3JbUKda2Rn7zO8+RHV1R5OnbRi7MjjntzCObSKu28Je3xMlvbEHTB1mjCtiTWWdr/D/PRzRlPvMZUTKeMPmOv9UJGeD5hLfyBLiCu9j2lyj/KWBF9PbHKX/Zd/Q3vhbdqzl4j3vUNb8izzF77L+q3vc7rGzclqB0ZdjC7vJjHXJu2OVdody7Q5Fwmaxkj7drg++Me0OsZw6buw64VBFragBa06JAO0hqJLepiKeEVAUTcVjd3pajumSF62lhuDWYyhnKztmqN9UvcqBLQcEqBv6kUXydI2cY7EyNvYvYO4GyfwNE3hbZnCI2fC9CsSovNHiYgvE4qvEO5ao6lrk+bENo2dG4xuPyXeL+yBVrqmjtFlPAv7sqgvVGTVW3rUuiYmlz9jbe2PmBr8mKHUbcZ63mOy9wHTPaLZ6iGz6UdMpx4ym3rEYvojml3jvFVjl+BHBpc5+OFv6Rx9l2j2Ap19V2hNHTC48YSNRz+TC5NUnbKi1rQQ86zT5dmhw7lCu3OZqGORNscCrfY5fIYhFmPvs5J8H6suhlOfwKLtwKgRakgEZ0FFDanKZoB0Q1VltWDR/SAJcGCO9GFPTGEICr2blQSYIjlJgLwr8pCAhCRAH8nRNnaOxNDb2DyDuEPjuBsn8TRN4m0WRBRnglBJbbP4JBFz+NvnCXQsEOxcIhRbpTG+QXN8k+b4Ni2xLcZ3v8DT1M9bVUa0wTSB7UuYE6OcPuWUtxINTNxjcuwJhfg1BlK3GE7fYSR9l7Hue0yk7jEpZkPyPtOp95lLPSLsHFbuhqnSEsrNsvvjvyE+dZuWzAU6+q/Qmj5DdvF9tj//FQZ7q7QrorYbcS2Q9O7S6VyV4Lc5l2hzKuBH7LOErBPEXeucz3+F35zFoe/CKglQvCGRK5KRsTDGggD1kXpA0RDL/nWRCFMIsMUmMAQyUoQ6EkbwOAIMTRn0LXnahs+Q6LuE3T2IOziGOzShkNA4hbd5WiEhMoO3nIS2OfzReQLRRULty4Q7VmnqXKc5tkVTdJ1U/1WGVz/gdLUSQbqnN1C72mWkG2yZZGnpG3rbL1FIXqc/dZOB5E2GkrcYTtxkNHGLsa7bTCbuMZV8QMAxWARfjb93mLUf/YqO2Vs09Zwh2n+Jlp6zpOcecPDVX2MPpyX41XUOwvZREv5dqfdLo7/NsUSrGP2OOZodszTZpmm2TXEu84IWx7BUQdIOaCIyHhCJOqF6Dm1Avc73GgGHNqDaIQ2vaLAy+HvRB3pln4+psVc2uSoERNA4O9D6Ehgasxia87QOHtCVv4DdNYA7MIo7OCFngics1JFiEwQRvpYZRSIz+CPzUoJtCwTbFglFlwlHV2lq3yAcWSEzfIv++ftUV7upUXtxTa2idkY5ccKEKzDA6vK3ZDqvkIu/Q1/XdQYSNxjoepeB+A2GYjcY67rJaPwWHluBEzUiytUTyE2y+MM/JzL1DuH0Di39F2jqOSA+c4cz3/lb/LExOUNO1dnxWfpJ+Hfo9KzR4VohKlSPGP2ORQm+GP2SAOs0Eds8Z3u/JGzpwyEI0BYJKLqi0u0/VEG6sqJ8RTQsCWjMSQL0vh70/l5ZYDE29SpGWB9CbW6RBW29N4ExlMHQlKe1/4B49jw2Zz8eQUBgHE9wHI+YCYKExkm8jZP4xGxonsYvyZhTCGgVskCobYlw2zKNkSUiHduMrz7G4kxy8i0b2sY0/rUzmLuGqK52crLGQar3HJMjn5BuPUeu8wqFznfo67wqZTh+k76OK1iNiaK3YyIyscbKj/+S5om3Caa2aCqcIZDepmPqJtvf+WtC3TPS/T1V58JtypHw7dLpXqO9CL4wuq2O+UPwI3YxA+YImscpBM+z2/MpDp1ihC06ERVH0GgUL0jMYNkpccQGHDMDhA0wBHuwd4yj86al2GOTGJtzMiCq14VRGVvQ2NvReZIYQ1kMTTna+g6I957H5ujD5RvB7R/FExhTSCgS4RVEhIVtmMLbNIWveUaKv2WWQMscocg8oZYFQs0LTC0/JRSZ5K0qnexudo2v4Z7fwTO2jtrRwcmTZnnn/MjgPcZy79MTOUeu/RK56GUGYjfoaTuHXh+V/TwC1LbFPZYE+OOXCXRv05TfJ5hYJzJ2ifkXv8CfnJQkibjCZcqRFGrHs0bUvUKba4XWkt6X4Cuqp8UxR5N1kqBpkkt935Jv3MGq6cCmi8lgTMQCwgsqRcPKDRq/hwAxunTuBPbOCbTubvTetKzzmiL9nK53Ua9/RYDencQUzGJozNGWPyCePofNUcDlHVFI8I0oJBTFGxzHGxrHF57AF57E1ziJv3EKf/MMgaZZgk1z+IKTDE48JN13mZMnLFRX2zHH+3BNbuAQ6fHBJWzd4zIlcuKUBb2xg4XJLyjEr9PdcpZC+xU6G1dpUDfKz09UWYjvXWb6258S6j8gkN4iXNjDl1yjdeJtJp/+EFenqB3oOVnnwmnM0OXfo9OzQVQA71oi4lwkUg6+lBkCplEazRMcZF6wk/4UhzZ5GA3LNLXMCYl0RDEQExqnnIDDmvCRVLQLjTWKTRDgSqH3pDE192NtH5HhvjIDmtFZ2zG4E5gCGYzhHG3ZA2Kps9hsBVyeYUW8YiaM4fGPKc+BcbxCghP4hIQmFQlPE2icweMbI9F9gaGxO9TWBag+7UQXTuMYWMSem1OkdwZ7z4x0FGrqAzJ17Pb0MTvyKfnOqzT5pqWqfOstg8wLZa4/YPSLH+DNbBBIrxHObUvwO1ZuMv7FD7BGeqXBPVVrw2bsJu7bpsOzQat7hYhTgL8gR3qLQ6gcMepnCFmn8BtHyfj3uVh4yWriPl5DL05DQkbCh/kgGQkH5WpaFbkgYYSPnwFiAYx6XaNUQWIG6MQsCGSxxyaoUQepFzrN0ILOEsXgSmD2ZzCFcrT1HhDrOoPVmsPlGsLlHsbtHsHlGcPtFTKOxz+Bxzchn73+SbwBRXzBabmtuXWN0Yn30elaOX3CKteFcGRmsfdMYeuexJaawJYYxxYbVdSit5uaWg9vnTDT3DRLpGle9vMLt7XBEKDw4GOy957iFWmP3nUC2XU88UViW3cZffI9TOEMb1XpZa3BZkjR4RMqZ5U217Ic9S2OBWW0O4SxnaHRPkXAPCoDsr2eL3gw9qf0B/exa2IyGecwCP9fjH4lClY8ICUKlrWBP4SA0pI1trYRdN5e9K4UOk8Pjs4pGkwReZOD2tCsEOAsEhDM0tazT2fsDFZLHqdjCJdzCLdrGLdrBI97FJdnVBLhEeIbxytJKJEhyJlkdPwRgeAQp6rMMuln6RjGFh/HGhvB0jmMtWMYa3QQW+sgtpYhbC2DqC1tVNeIVVQcMlF3ssqCrTXL8Ocv6Ty4g7NjDn/PGoHedTxdi8QP3iP/3mdoHR2ceMsmk31OU45O7zpR97L0+Vuc87Q45mkpGtkmxyx+8yhh6wRTHbe5Ofwjrma/y8WeF4SNBTyGFC59EqtW6P4oehEBa8KH/v9hsb7OK9PTryLhSvBLdqDWibmxgDGQR+dISbFHx9G5ktQ2BFDrBQHtGJxJzD6FgGhql87YARZzFqdjAKdjEJdjAJdzELdLkDGER8wKz0hxRihECHG4Bkkkz9KdPs/p0y5597oxmMHSOog50o8lMoA1MoClpR9Lcx+WpgKWUB5rqA+DPSF/s+jeE6M5ODjPyIs/IrJ0FWfHLP7uFbzJJVzxBZKX3id58ba8QePECas0ih7rAB3eDdqkrhfgz9HinKVFuJj2OcLWKQKWCTLhc5zNf8XF7NfMNN9kKXKfneSnePRpBXxheDWiKFNUPZpiQaZcxRdXTlECseIylJXgy4pYjWKILeEBtLYEOnsSc3gAc7hATb1YeqUZnbkDoyOJ2ZvBHMgrBHTsYTVncNr7FSkSUBKPewi3VE2juD2jeDyjeD1jeNxjZHPXMZljVNe40dhiygAI5TCF8pjCRRHvg1lMgSxmbw8aU5RasWTNSYfU+61r+2Tee4y/sIWraxFf7yoeAX5qidSVR7Qu78u6szDOAny/bZgOzzqtUt0oo1769fYZwrZJvMZhunxb7Oa/4MHkn7ObeMyQ/zwD/vNstn/IeOQKZk2H9PkF+CL3IyJfjUoJvkp14aMVMWmEi/cHHNMVIYs0tW5Upgi2lhG0lgQ6WxKDu0eqJVErkDOgSIDFk8ESKBDt2qcjuodF5MXLCJAkSBnE7TiqloSI1+HgPKnUeWrr/DSoQhhcKQy+DAZvD0ZvDwZvrxSjtxezJ4PBHqdeE1RWNnnLgsGfIn3rIbHzd7DHpmU92ptelmVQV3qZ5DsfEBpe4oTIalZbaahXwBf6vqTnhaEVzwJ8n2mEkG2Kyfgdzg9+zWznu5zr/pKZlpuMhC/R7z/HVuxj2h2T6NUtmDTRwyKMzH42hKgXvULH1NsVG6ALvbkmLKeK0uFrax5Eb+tGZ01IsUaG0dpjqDSNaAUB9iRWTxazP097bJ+O1l0sxl4ctr5DKZHhsg8pIuyDYxi3cxi3Y1iqqqbwIl2xfepq/ajUTegtXehtSfR2RQxSUhisCTT6VtlOefq0lVMnzLh7x+m595jmpcvYBPiyEUDUoedxpxZwdi+TvPYhDbY2Tp62oVKFCdpGpK5XRvssTULP22elqvFbJuhve5uDgecsJO7SbBkg4VzgIP0lQ6FLDAQvMBS8wFrnQ2zaTvTqZkmCBF8TLqaehbyhK0KxAUFpAw4XmytlRcuyozU1TgzeNEZvDq1JtOwJlzOPsbEgb1TQmtox2ZJY3UId5Il27tHRso1V34PdWsBuKxwhwGkbfEVCUcSMcNoGaAwuEO/co65O9NU0o9W1oTW0ozV0ojXE0BliqPVt1KqCMjN68i0r9aYmmpf2aD/zLs7eeWzxKVzpBVzd87hS87iSMziEpBaJX36A2t4mm2jd1gHpXoYdUzRKmSEk1c0IieAOO/3P2Bv4gp7gBkF9FpcuxUTkHebb7pD375Pz7THXepuJlss0NHhl/VdTTLgJ8MvVjqJRyhYAlHHAkXR0GUOHJbMiAbUuVKZWrOFBCYQgQG9PYWkdQm1qR6tvw2hLYHVlsHgKRNt36WjawqxL4zDnsVuFKCQ4rAM4rIOShJIos0F53ehfoCO6TV29yJu0lEkranWEelVY/ibRqX3qtA171yDxC7cJzZ3B1D6ELTaGPTmNIz6FIzGLMzWHIzElf2t4ao/IyllOVYt7foME7BM0OWcJOSbx28ZxGQflDJjtfp+DoRcMtV6k2TxMo2mQkLlA0FxgLf6Ign+fjG+LHu8mm10fE3VNUtfgkQ1ZpTaUhmPWm5OYygboI3HA72hLKYpoKBVG2hrKSxugE7PA3CWNokjSqXVtGK1JSYDVnSca3SXaKAjoxm7KYS+S4BAkWPpxWgZwCbH247L2SXHbBuSIDPvmibZulhEQQaVupr4hqFyQcC9PWFHbozTO7dG2cw1HZgFzdFyOfJG3MrUNybtw/CN72LvnsaXn8E9s07n7Dhpri+y602qjhF3zBO0TeExD+MyjFNrfZnPgKVNdN2mzj8sab9jST8BcwK5LkAvustTxHgnXMin3Glnfnrx5T7SfiFpvQ8Wor8SxUsoIKLsV9VAFlUXERTWktXVg8efR6DvRmRXdbG0aQGuJYzQnsDqyWF052lt3iIa2MGlT2Iw5bIY8NmMeh6mAw9SH0yKkgMuigC/EaRPE9BP0zhCNbNKgapIECD0tL0bUe6XH4sXVO0Xrzg38o7tyPSJzxxj22BTm6BjmznEaF87TtHhA09wZIuI21913Cc/uywaCkyct0ktymQv4rBO4TcMkGvdZ6X/CQvYRcc88IWNOdjgI4L3GXuz6BE5dN8vx+xQC+3S5lui0zzIZuUZPaI3qWofi47+hA06Cfcx2xQsS6ejSKoGlDys9ogbFIxHkWEIFNKYutMaY1Mkmb066niZjAos9i9WZIxrZIRrcwqhJYdUXCSgTu1GIIKMgVZQgw2kVhPTjto/S1rKBTt9OXYOyjI4ojZ6udmJsStM4u0t45izW2AyWlmF5N76lbQRjZEjec9C2fR13elwGZCL9oDK30GBs4XS1W56jtt6FSRfHYeiT6mcm+wHrg0/JNO4SNvcRlCKAz+IydMuRr2toIelfZq7jPTod88QEAc5FFmJ3MevbqakXa0IUR/4x4B/F8jU3tCwXdMwBsoWuIYDB0KUk5xxxaWg12g50hjgaUwJLqB+TowertQebI0t78w7RwBYGlQhKslJs+hx2g5ASEQVJgt3Yp8wKcx8OcxajvguNupX6hhA1EjQ3ek8C/9AG4al97F1TmML9WCMjcjEQc/Mg1o4JwnPnaJzZR+eKc/qknZpacZ+ui2rRYSfaaxpCaDXtmLVpvOYhstHLLPd/xnDn27RYhwmZCoTMffhMeVyGNHZdEos2jl7TKitac7HbdHu2aJfVrxmGGi+Ta9ySBfoSduUNzZVy/Awo74w7ZgchIjwX+tdqzlJbLwoJfqzBPnRiFug60epj6O3dWAJ5LNZu7PYc7c17RAPbGBpSWLQZRXQZbHpBRBa7Po/dUMBh7Mdu6sNizGLQdtDQoHg2p087ZE+qzt2Ft2+V0ORZ2eIugkFzk4iCBzGH+zE3DeHt26Rp/gKO2IjyBw3VLulz67Xt2IwZLIYUVkNaqkCXcYhEy1nmC58w2X2XdtcMQVOWkKUfv7mAx9iDUyc6Gbowa0QRJUpDnY/e8BYjzVdotU4TdcwTdSww33EXs66d6jqxksrvIaCo1is/e3V/QFlzbuXBgoC6er/0YrTaDhkZC7/f4smj1baj03ei1XVgcvVi9RWw2XN0NO/T5t/C0CBGUZEATVaKVZvDJmaFvhejLoVG03bo2YgCkAiotI5OXN2zBId2cKeWsISHJfjW5mGsjQOYQ30449PyDkt3dh6VOUrNaQ/19T5UmiZsxl481mE8lkFc5j5s+gxN7jnGMw+Z6/uEVGidsEnxaoSe9xhFI5UAXnSzifqtCKZalSDNmmOq8zattllaHTM0WcYZbL5EKrgsF/qoBL8S5N8lSi5IV7pT/k03aIjtPmyWHA5LgbriKNVaOtEZ45IUrSDBGMcS6MPu7SfefEDUt4W+Lo5ZrQBvVmcwqXswapLoNB0SKJUqRF2d8Gy81GsbMQZ7cCdn8GaWsLdPYPT3Y/YPYAkPYQ0NYg4MYGufJDC4hbewjNbdRa2oEdf7aNCEMepjEnC3ZQinuR+LPoPT1E9v50Wm+x6RbTtLk3mQoFEY2D6p552GbmyyaiVSCFEMaqWzWbQoisBqtPMqXZ41mqzjNNvGaXfOM9F+DbUqLAs2lXj9IR6Q/Lw8DvhdM0CIaA00G7uxGfowm7qVe6FqfXJRIuHOCQKEPTDY0pi9BRoD84SdM+jUXXKUG/UJ9PqYnDEaTYSGhkZ5K0+DphG9PS6jak96GW/3MrbmMcyegmLc/X2Y/AWMvgKWyATenLipY13moRoaBHliFAXQaluwGXpwWgZxmoaw6rNYDVk6mrcZ7/uAwcRVIo5xAkZl1PtMOVyGHmy6RLF9UCTOWmUUq1U3yrSxyAD0NO/SG9ojaB6iyTZOyDTCePQaYUc/bwndfwywJQyPw7L8c+UOmSMElH1YZKh0oHDbDPpOrLqMdC3N5h402hZUIuoTvfD6TvSmBHpzCr05IV8bTOJ1Us4Sqaa0rWi0rWj17TKdYA734eiYxBWfxR6ZxOIbxOTKS/DN3j7M7hwmdxZL8zAucWNHZhlLuB+VCMbqgjICV2tbMYnmJ+ni5rEaejFrewh5ZxnI3GU08x6d/kWCxrxUNT5zHrehB7uoVMm2wQ4MslpVTB+InH2DX3pQHcF5cpHzBIyDhKyj+Iz99AZ36W3akWsFHasxJG6v53wqSTgkoJSOlqtglTEklyU7cgJxS2UIuzmDQdWFUZ2UiTaLpRejOYVRgp9Eb0lisCQxmbsxW3oxWTOY7L2YnFnMvryMpO0tYzgjk9jDo5g9fZjsGUy2DGZnDrMrh0k8uwtyJriTC7jjM1j8WVTaVlT1TbIxSqNrw6Drwiq9qj4JvEGdwGEukI69zWjuIYnmXYLmAQKmAn4BvDGDQ+h5fVw21Rq17dLD0aqb0ajEqBftIj5O19hp8o1RiF7GbxrBbx7Ga+iXjVfD7ZelO165etZrJFRue4Mc5oKkF3SEgNenUHW9E50uKiNbfUMMfUMXJk0KiyEr8/4WSw6zLYfZkcfi7MfqHsDqGcTqHcLqG8Tq6cfsKmCyZTEJciy9mK29mG0ZTNZehQRvH46WCVyxORxtExhdPWhUragaREWpVaowgzaBWZfBKj2pPGZNGpO2h9bwOkPZ+/R2XJL9O8Kd9FkKuE1Z7AZxC5E4rngHi7YNreYV8ML7Ep6TWAMj5B0mG72IzzSI1ziA29hP0DTMUPRt2VVxosZ2tHukOOpL60O/kZhjRBIg/lWuVJB5pb9eJ0C2r9e5MRrj2Ew5jKoUhvoExoYkRpUiBlUKo7obowSlG5MujUGfxmDowWhMYzYpYjQrIokQhAUGcUQmcEbGsQT6pQpTq9pkPKDTRKXRNmpEiS8t3VmLNodJ04tR1U3QNUs+fZd8902aPbN4TVl8pgIeUw6HcD/1ojAuRn0HRlmhEqlixQFQcjaKAyJa3sP+CVLRM3iNg7gNYtb04dH3kY9cwG/vk3fkvLY+dHGFXLmQSQmzChV+uG9pe/EzYb8UAirWjT58Lb+g+CXyP1mUNdP0hhg2Sx6zPiOJMAkSBBn1Sel6SlIaElJVGbXdGHXdRSIE8L1YHHlsngEcwVEc4XGsviGM1l50mk60KjE6o9K70mu6ZDRtUvdi0QhXtgeTOoWuXuj9AZIdV+jvuU9HeAOfiF7NOdyiHdDQi02fUoAXbqUAXh1Bo25GLRJmZbeRCrdXxDfNjXPEmndxGvpw6ERLYQ67Lke66QxNrjG5RFkloApOxQFaBuwfJHIZ+yBVGnPw78uV02XEW8nucb6tMD4eVJoWjKakDNDEjLDoFQMo1IFBk5Luplnfg8WQwWrJYXP0Y3MNYXMPY3MPYrX3YZK6OyXVmV7ViUEjIs84erUgTwAvAO/FLETTg64+Jkd9W2iLfPoeibaz+IW/b8zjMRdwGUWwpwBvLBpYpThSUjchqW6EByYG1alqJ3pDO20tqzT5F7FpM9hF6kRE7toMXY17NHknZYmzdP3llcOS2pbvKwdu+fvj7EKdR/59Y5XWHPpU3IZ/HAFvEuWkwm74UauaMehiWExpGSvYrHl87kl8riks5rwszFvNOSymLGZdLyZ1Ws4SOVNUSTmiTUJtqYUKK6oxVRpjQ1qCbVT3yH11dQmCjlly8Zv0dFwh5BzHbczikQm+LDZDNxZdArNsA3xlYLVlwMuMar3wchQj6nL3E23exGsbxaIWeZ8sFm2PTJ3EG/cIu8ekxyOywW/Cpnx7pQap3FYu4pwqbfDfVuksTTNaU6NiQCR7R5msPFARpatL+OKqBlH9iciLtoiCtL5XBmGt3k0ZiBkbUlIlmYSqktJdBFzYCwF2UeR+Za/rk+jrE2hrYjgNQ6RaRd/nbSL+JdwiX2PKSrEb01ilnhddCMUb49QtaEp6XgIfoF4AL5adrPVgNMcJhecJ+ecl2BZ1GqtO2JQUToMIJPfxOQdke37pf2nKQTwyC44B/feKPKcPtS74r6vURl+TxhT6d4fLFZT+xKHyoIovlX9i2RCQBAgf36DtxCK9jR5afRtEPOtFlVEG8h8gpoZuTPVJdDWdkqz2wDb52C06wzt4LcO4TAVc5hx2Y68E3lzU8wZhrIvAq4vgy1KgsF0iGVfvw2CO4w1MEPDP4jD2yQEhvCizWsy2BD7bGJ2ikmdJyYK91ArHXL+UipF9qK5/Dwl1orZSJ9z6ABpj6B8o/x9jDv0L8fetyp+2vX5QpSisi/y30KfKDBAEmMVI1HfT6lujxb2Ktq7jEFhF5RRBFjPgGPCFStLVxdDXxgjZ5+iNXiPRfA6/dQSnIYPLlMdpFOomhUWfkP58KZASqkbdIDwbRb8r4PnQ6CJY7D14feP4PdMy+ypmmARf3Y2hvguzuodG/yLN4UU02mZOyUDr9es+cv3H3Nb72j7HkCFIEgSodSF0ptCjIgHhl1pTk1wdvPKA40TOgAafnN5ipGk0zRi07Zh0XZj0SZo9y7S4lyUBJZVTLseRoG9IoK2NKRnL5ov0RK/R5FmWuR2XiHSNIr2QKo74dgzqNrRixEvgw3JJAPlbtC3ojZ0yvnCIHiT3GE77MGZtrwTb2NClfF99HH19F27bMM1NKzhcBarrFHf0dwEopbxufmT78fbglSjECRWmMYb+g8boT0oCdKZwXmtplH/KIJdoP/bgo6KoIdHrKArQTei0bRhFN5i+S9Za2/3baGsVNVI+8iuJMKgE8B3SzewM7pJpu07Eu4rHNIzHPIzHNorbOorLNixryXZLHzZLAZsw7JYMFmsWq62AzdaPwz6IwzGEwzaIzdQnYwURqwjgDQ0JKfq6GLr6OFZTH4GgaAAeR61vKf6fTNk/SP0eNXwoRRL+EMyEyPS+LoDGHP7vq6pKf23o9dZqTKF/qjGH5Qrf5YHYm06sVIAChwQINSRy8KLaZNWnSTSew6EtSJ9deDMlb0cRhRBtXacEqMm5SKbtKvHgPj7jMC59Hy5DPw59QfrkNl1O5qEUyckoWFTahJj1wrvKYNKkpVGXIMvRHccgRrt83yWBF2rQJoougWnZGKw3dcrlhZVY4BXg8nplcFXKi71+/a9wOB6fI/uU8kaiXtHgRWNpQmMO3Tv8FyWphkyBNZ1Y5FpXSk3/npPKLxa97kLvNqIWLp/sgxcGsYOQY4LuxouYVGm09THp78sRL13KmATfZx4n1XyJ7pa3aXQtSfXjMgxK4G26XmzCJVSnZQAmUw6HakvYExGFKyJH+KGIkR5HXydAFyQIu9Qr+498/kmc3iHZRSdv8H7D2s5Syv74s/SXia/t8wcScHiHv/T9gwL8/0mr9eqOENBV1XVaYwz+11pLE/W/ZwGn8i+Ws0C23ynGWK+JYpRdwTFavIt0N18kYJ3GItSBNH7dEuh46Aw9kSs0umZxGHIyb++xDOGSns6QrJaJMqZFK4Iw4aWUCBQAdymjuqjHD0V8pkrKgNAq7IboN/KM4nQPYrSmZPpbLr5dVwH84Sh/BaayIEhphZY3J9l+P/iKiAW/azU+NOJfPkzBc0fALz1UxsZmjbnxf9eYhCp6/SSVohAgvCExC8QtmE3o1IKEdkmA8Ix8tmG6GvdJhM9LFZNsPEey6RzN7gUcokSpE+lhkVwrBlJioQt9FxZ9D1ZTFqtJdFQotWOblEKF9Mmypt3Sj8M2gN0xiM1ewGxNozN2ypszlP+fdL7xn/QOR3FJ7ZRG/mGXyPHHlD9XSvl2ueS9yovW3ITGFPhvKnE/8lCbQje04uZrQ/FvDYtxwZtEIaAUlIXRqkR7nnANBQkivSDuFI9hN2akR+M0FbDoRKIugVUvyoApzNKlFAseifRBOzqR+RRtKcK7kaK0qIjypVYnyqAd6EWDmBB9h+yeU4v6hEb5T0m5tkRxTQn5f77H/O7D3y+Taa+kBP5xI74c1D9M9bzqqVIbQ8Lw/lu1IZSuxPy1h8YU+rlO/KejXvkr81pRNjzm5KVEnYgyRRu5dEsbxHJdYp0ccWNCVAKqqCSR0RQiUsLxojsptgtfXqSIRaZSlANb0DY0oWkQxZGwPG9dfdG3lyunCHDd1NS5FBEjWwAtRrdIGbz2O9+cRjiUCgLkGtllqeU3gX1IXhGL8ueSiNEv/qFWJ1S7ITRSifWxj3qz16Yxhf+5MMriYPHl5cstvvoBisi7PuqVRlQxE8SoValEDr8FfZEISYZaFLuFiFyNEJFqFmvqiLxNRKowdYPi16vqRSQblOQqHpdwDspG4Gtp4dcvvny/40CU28o+k9d5SMDvD7bKU8tHvlsMFNnU7EFtDCIGs8YUeFaJ8+981Js8do05/E+0VqG3xGJD4sccJaF00QoJYhYIKZGgqCSNSFWIJlvZNSwykyItLFIGpZ5PkSIWqQNRJ1aOE6NeEirBL5/2RTVwKEcBOQS55LmU/QP2keOKI1emksvALxGgqKDiLCizD6XveI2IChEzVNzsLmypcGpUptB/HPivHt5ajTH0XJxEYw6hEi6qiJYFu+IOjwrmS7FByS6IQE2M4lLSTojQ58oMUaQEukyaSdCPA74IUNFLOfTNy4CT+5YIKnkvx0j5+nPi+CPr0RWbE6QqKhFVdn3CIJeTVQm8XFxK7KMNSOA1ptD/oTY1jlei+h/9UJkDCxpz8H/UCrtgDMn/4lKIeJ39EmAKOIKEIhEyOVYSURAR24S86qF/pW6Ojm7ZNv8G43gIyO8AWpFX/2J36F4KKZYTS9vkmhkqZV26o6O+jKDXgBeG1kO9xo/a1IjIKmjM4X+sMvlzlVj+Jz/U6majxhT+U40p9B8ku2KdfZG6kKAoRZojy/Ie0a0KsAJsZYaUpKx/vjjCXwH/6lyvwCrXu0WDW3QdD7cX5dW+SoJRiWpFgHV0v9K6GK+9Lwe5rOYr3xczmoqB90ochLrRCXVtCf8PGnPoUiV+/789NMbGpMYU/rnG3PivZEhdIkMXkJ1e5V7BoXp6bdoKg6qkil/dnVkGeHE6H74vLV1ZCUzZ/m/eVjzvITHK6K4k88h3FwMnsWbpq/+ULBIkHA61X16v2hhWfHtLWARY/63G3HhPrw9oKzH7L/JQO5qNKkt4XmMNvtCYgiKP9C81ptD/qxXriJrCckRI31c8y9dlItYZMijPpfdiX0XK9208cozwyFSH+xU/K52/8jsOj6085+v7iwGkLYr434BXxwVRm4rHF69JXJ/GFPp/tObwv9Saw78VFUWNLZCoxOcPffx/TO21lGcWIuIAAAAASUVORK5CYII="

def _get_app_icon_bytes():
    if os.path.isfile(APP_ICON_PNG):
        try:
            with open(APP_ICON_PNG, "rb") as f:
                return f.read()
        except Exception:
            pass
    return base64.b64decode(_FALLBACK_ICON_B64)

def _get_app_icon_data_uri():
    return "data:image/png;base64," + base64.b64encode(_get_app_icon_bytes()).decode("ascii")

PORT = 8765
POLL_INTERVAL = 2.5
PAUSE_WHEN_ALT_TABBED = True

_state_rev = 1
_cached_data = None
_data_mtime = -1.0
_exe_exists_cache = {}
_undo_stack = []

_nvml_lib = None
_nvml_dev = None
_nvml_name = ""
_nvml_checked = False
_perf_cache = None
_perf_cache_ts = 0.0
_perf_cache_lock = threading.Lock()


class _NvmlUtil(ctypes.Structure):
    _fields_ = [("gpu", ctypes.c_uint), ("memory", ctypes.c_uint)]


class _NvmlMem(ctypes.Structure):
    _fields_ = [("total", ctypes.c_uint64), ("free", ctypes.c_uint64), ("used", ctypes.c_uint64)]


def get_system_perf():
    global _nvml_lib, _nvml_dev, _nvml_name, _nvml_checked, _perf_cache, _perf_cache_ts
    now = time.time()
    with _perf_cache_lock:
        if _perf_cache is not None and (now - _perf_cache_ts) < 1.8:
            return dict(_perf_cache)

    cpu = round(psutil.cpu_percent(interval=None), 1)
    vm = psutil.virtual_memory()
    ram_pct = round(vm.percent, 1)
    ram_used_gb = round(vm.used / (1024 ** 3), 1)
    ram_total_gb = round(vm.total / (1024 ** 3), 1)

    gpu_util = None
    vram_used = None
    vram_total = None
    gpu_name = _nvml_name

    if not _nvml_checked:
        _nvml_checked = True
        try:
            lib = ctypes.WinDLL("nvml.dll")
            if lib.nvmlInit_v2() == 0:
                dev = ctypes.c_void_p()
                if lib.nvmlDeviceGetHandleByIndex_v2(0, ctypes.byref(dev)) == 0:
                    buf = ctypes.create_string_buffer(96)
                    lib.nvmlDeviceGetName(dev, buf, 96)
                    _nvml_name = buf.value.decode("utf-8", errors="ignore").strip()
                    _nvml_lib = lib
                    _nvml_dev = dev
                    gpu_name = _nvml_name
        except Exception:
            _nvml_lib = None

    if _nvml_lib and _nvml_dev:
        try:
            u = _NvmlUtil()
            m = _NvmlMem()
            if _nvml_lib.nvmlDeviceGetUtilizationRates(_nvml_dev, ctypes.byref(u)) == 0:
                gpu_util = int(u.gpu)
            if _nvml_lib.nvmlDeviceGetMemoryInfo(_nvml_dev, ctypes.byref(m)) == 0:
                vram_used = int(m.used // (1024 * 1024))
                vram_total = int(m.total // (1024 * 1024))
        except Exception:
            pass

    res = {
        "cpu": cpu,
        "ramPct": ram_pct,
        "ramUsedGb": ram_used_gb,
        "ramTotalGb": ram_total_gb,
        "gpuName": gpu_name,
        "gpuUtil": gpu_util,
        "vramUsedMb": vram_used,
        "vramTotalMb": vram_total,
    }
    with _perf_cache_lock:
        _perf_cache = res
        _perf_cache_ts = now
    return dict(res)

def push_undo(label, data_snapshot=None):
    src = data_snapshot if data_snapshot is not None else load_data()
    # Skip deep-copying bulky cached scan results into every undo snapshot
    shallow_top = {k: (v if k in ("storageScanCache", "history", "notifications") else copy.deepcopy(v)) for k, v in src.items()}
    snap_exes = copy.deepcopy(GAME_EXECUTABLES)
    _undo_stack.append({"label": label, "data": shallow_top, "exes": snap_exes})
    if len(_undo_stack) > 15:
        _undo_stack.pop(0)

DEFAULT_EXECUTABLES = {
    "eldenring.exe": {"title": "Elden Ring", "launchPath": ""},
    "cyberpunk2077.exe": {"title": "Cyberpunk 2077", "launchPath": ""},
    "cs2.exe": {"title": "Counter-Strike 2", "launchPath": ""},
    "valorant-win64-shipping.exe": {"title": "VALORANT", "launchPath": ""},
    "bg3.exe": {"title": "Baldur's Gate 3", "launchPath": ""},
    "bg3_dx11.exe": {"title": "Baldur's Gate 3", "launchPath": ""},
    "minecraft.exe": {"title": "Minecraft", "launchPath": ""},
    "javaw.exe": {"title": "Minecraft (Java)", "launchPath": ""},
    "helldivers2.exe": {"title": "Helldivers 2", "launchPath": ""},
    "witcher3.exe": {"title": "The Witcher 3", "launchPath": ""},
    "gtav.exe": {"title": "Grand Theft Auto V", "launchPath": ""},
    "rdr2.exe": {"title": "Red Dead Redemption 2", "launchPath": ""},
    "hades2.exe": {"title": "Hades II", "launchPath": ""},
    "balatro.exe": {"title": "Balatro", "launchPath": ""},
    "stardew valley.exe": {"title": "Stardew Valley", "launchPath": ""},
}

IGNORE_EXE_KEYWORDS = (
    "unins", "setup", "redist", "vcredist", "directx", "dxsetup",
    "crash", "report", "launcher_helper", "updater", "patcher",
    "eac", "easyanticheat", "battleye", "vc_redist", "dotnet", "physx"
)

state_lock = threading.Lock()
main_window = None
live_status = {
    "activeGame": None,
    "activeExe": None,
    "isPaused": False,
    "currentSessionSeconds": 0,
    "pauseOnBlur": PAUSE_WHEN_ALT_TABBED,
}

# ==========================================
# 2. PERSISTENCE & STEAM LOGO FETCHER
# ==========================================
def load_executables():
    merged = {k: dict(v) for k, v in DEFAULT_EXECUTABLES.items()}
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                saved = json.load(f)
                for exe, val in saved.items():
                    if isinstance(val, str):
                        merged[exe.lower()] = {"title": val, "launchPath": ""}
                    elif isinstance(val, dict):
                        merged[exe.lower()] = {
                            "title": val.get("title", exe),
                            "launchPath": val.get("launchPath", ""),
                        }
        except Exception:
            pass
    save_executables(merged)
    return merged

def save_executables(exe_map):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(exe_map, f, indent=2)

GAME_EXECUTABLES = load_executables()

DEFAULT_SETTINGS = {
    "accentColor": "",
    "customBg": "",
    "bgBlur": 18,
    "bgDim": 0.45,
    "uiDensity": "comfortable",
    "borderIntensity": "default",
    "animationLevel": "full",
    "cardStyle": "rounded",
    "cardSize": "auto",
    "cardShowPlaytime": True,
    "cardShowGenre": True,
    "cardShowStatus": True,
    "cardShowFav": True,
    "cardShowUpdates": True,
    "showShelves": True,
    "quickShortcuts": True,
    "confirmRemove": True,
    "viewMode": "grid",
    "autoFetchMeta": True,
    "defaultSort": "recent",
    "defaultFilter": "all",
    "trackingEnabled": True,
    "minSessionSeconds": 5,
    "defaultLaunchArgs": "",
    "runOnStartup": False,
    "minimizeToTray": False,
    "performanceMode": True,
    "autoMinimizeOnLaunch": False,
    "offlineMode": False,
    "showPerfMonitor": False,
    "uiStyle": "desktop",
    "fontFamily": "system",
    "importedFonts": [],
    "enableIgdbMeta": True,
    "enableSgdbArt": True,
    "xpEnabled": True,
    "xpPerMinute": 1.0,
    "levelBaseXp": 100,
    "streakMinMinutes": 5,
    "masteryThresholds": {
        "bronze": 1,
        "silver": 10,
        "gold": 25,
        "platinum": 50,
        "diamond": 100,
    },
    "homePrefs": {
        "featuredGameId": "",
        "hiddenSections": [],
        "sectionOrder": ["library_random", "continue_playing", "play_next", "gaming_activity"],
        "limits": {"quickLaunch": 6, "continuePlaying": 4, "playNext": 5},
    },
    "compactMode": False,
    "autoCheckUpdates": False,
    "updateCheckHours": 24,
    "notifEnabled": True,
    "notifDesktop": False,
    "notifCategories": {"updates": True, "achievements": True, "milestones": True, "backups": True, "library": True},
    "gamepadEnabled": True,
    "gamepadDeviceIndex": -1,
    "gamepadMappings": {"confirm": 0, "back": 1, "play": 2, "search": 3, "prevTab": 4, "nextTab": 5},
    "enablePerfIntegration": False,
    "perfIncludeRtss": True,
    "recExcludedGames": [],
    "recDismissedGames": [],
}

SETTINGS_CATEGORY_KEYS = {
    "appearance": [
        "uiStyle", "accentColor", "customBg", "bgBlur", "bgDim", "uiDensity",
        "borderIntensity", "animationLevel", "fontFamily",
    ],
    "layout": [
        "compactMode", "viewMode", "cardStyle", "cardSize", "defaultSort", "defaultFilter",
        "showShelves", "cardShowPlaytime", "cardShowGenre", "cardShowStatus", "cardShowFav",
        "cardShowUpdates", "homePrefs",
    ],
    "library": [
        "autoFetchMeta", "enableIgdbMeta", "enableSgdbArt", "offlineMode",
        "autoCheckUpdates", "updateCheckHours", "recExcludedGames", "recDismissedGames",
    ],
    "tracking": [
        "trackingEnabled", "minSessionSeconds", "showPerfMonitor", "enablePerfIntegration",
        "perfIncludeRtss", "xpEnabled", "xpPerMinute", "levelBaseXp", "streakMinMinutes",
        "masteryThresholds",
    ],
    "launching": ["defaultLaunchArgs", "quickShortcuts"],
    "notifications": ["notifEnabled", "notifDesktop", "notifCategories"],
    "general": [
        "runOnStartup", "minimizeToTray", "performanceMode", "autoMinimizeOnLaunch",
        "confirmRemove", "gamepadEnabled", "gamepadDeviceIndex", "gamepadMappings",
    ],
}


DEFAULT_EXPORT_PREFS = {
    "cardBg": "#0d0f17",
    "transparentBg": False,
    "bgGradient": True,
    "bgImageMode": "none",  # none | featured | custom
    "bgImageUrl": "",
    "bgDim": 0.68,
    "accentColor": "",
    "avatarSize": "md",  # sm | md | lg
    "layoutStyle": "showcase",  # showcase | compact | detailed
    "aspectPreset": "discord",  # discord | social | square | showcase | wallpaper
    "resolutionScale": 2,
    "showBio": True,
    "showMemberSince": True,
    "showLevel": True,
    "showXp": True,
    "showStreaks": True,
    "showMilestones": True,
    "visibleStats": [
        "totalPlaytime", "gamesOwned", "gamesPlayed", "gamesCompleted",
        "achievementsUnlocked", "achievementPct", "currentStreak", "longestStreak", "totalSessions"
    ],
    "featuredGameIds": [],
    "maxFeaturedGames": 4,
    "selectedAchievements": [],  # list of {"gameId": ..., "title": ...}
}


def _normalize_export_prefs(raw):
    out = copy.deepcopy(DEFAULT_EXPORT_PREFS)
    if not isinstance(raw, dict):
        return out
    for bk in ("transparentBg", "bgGradient", "showBio", "showMemberSince", "showLevel", "showXp", "showStreaks", "showMilestones"):
        if bk in raw:
            out[bk] = bool(raw[bk])
    for sk in ("cardBg", "bgImageUrl", "accentColor"):
        if sk in raw:
            out[sk] = str(raw[sk] or "").strip()[:300]
    if raw.get("bgImageMode") in ("none", "featured", "custom"):
        out["bgImageMode"] = raw["bgImageMode"]
    if raw.get("avatarSize") in ("sm", "md", "lg"):
        out["avatarSize"] = raw["avatarSize"]
    if raw.get("layoutStyle") in ("showcase", "compact", "detailed"):
        out["layoutStyle"] = raw["layoutStyle"]
    if raw.get("aspectPreset") in ("discord", "social", "square", "showcase", "wallpaper"):
        out["aspectPreset"] = raw["aspectPreset"]
    if "bgDim" in raw:
        try:
            out["bgDim"] = max(0.15, min(0.95, float(raw["bgDim"])))
        except (TypeError, ValueError):
            pass
    if "resolutionScale" in raw:
        try:
            out["resolutionScale"] = 1 if int(raw["resolutionScale"]) <= 1 else 2
        except (TypeError, ValueError):
            pass
    if "maxFeaturedGames" in raw:
        try:
            out["maxFeaturedGames"] = max(1, min(6, int(raw["maxFeaturedGames"])))
        except (TypeError, ValueError):
            pass
    if isinstance(raw.get("visibleStats"), list):
        allowed_stats = set(DEFAULT_EXPORT_PREFS["visibleStats"])
        out["visibleStats"] = [str(x) for x in raw["visibleStats"] if str(x) in allowed_stats]
    if isinstance(raw.get("featuredGameIds"), list):
        out["featuredGameIds"] = [str(x).strip() for x in raw["featuredGameIds"] if str(x).strip()][:8]
    if isinstance(raw.get("selectedAchievements"), list):
        cleaned_ach = []
        for item in raw["selectedAchievements"][:8]:
            if isinstance(item, dict) and item.get("title"):
                cleaned_ach.append({"gameId": str(item.get("gameId") or "").strip(), "title": str(item["title"]).strip()})
        out["selectedAchievements"] = cleaned_ach
    return out


def _derive_member_since(data):
    candidates = []
    for s in data.get("sessions") or []:
        st = str(s.get("startTime") or "").strip()[:10]
        if len(st) == 10 and st[4] == "-":
            candidates.append(st)
    for g in data.get("games") or []:
        ad = str(g.get("addedAt") or "").strip()[:10]
        if len(ad) == 10 and ad[4] == "-":
            candidates.append(ad)
    if candidates:
        return min(candidates)
    return datetime.now().strftime("%Y-%m-%d")


def load_data():
    global _cached_data, _data_mtime
    if os.path.exists(DATA_FILE):
        try:
            mtime = os.path.getmtime(DATA_FILE)
            if _cached_data is not None and mtime == _data_mtime:
                return _cached_data
        except Exception:
            pass
    default_settings = copy.deepcopy(DEFAULT_SETTINGS)
    default_struct = {
        "games": [],
        "sessions": [],
        "activeSession": None,
        "collections": ["Favorites", "RPG", "Multiplayer", "Backlog"],
        "smartCollections": [],
        "quickLaunch": [],
        "playNext": [],
        "history": [],
        "notifications": [],
        "storageScanCache": {"scannedAt": "", "games": {}, "drives": []},
        "windowState": {"x": None, "y": None, "width": 1280, "height": 820, "maximized": False},
        "profile": {
            "name": "Player",
            "bio": "",
            "avatarUrl": "",
            "createdAt": datetime.now().strftime("%Y-%m-%d"),
            "showcaseGames": [],
            "hiddenStats": [],
            "sectionOrder": ["overview", "showcase", "milestones"],
            "exportPrefs": copy.deepcopy(DEFAULT_EXPORT_PREFS),
        },
        "scanFolders": [],
        "theme": "indigo",
        "settings": dict(default_settings),
    }
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                loaded = json.load(f)
                for k, v in default_struct.items():
                    loaded.setdefault(k, v)
                if not isinstance(loaded.get("profile"), dict):
                    loaded["profile"] = copy.deepcopy(default_struct["profile"])
                else:
                    lp = loaded["profile"]
                    for pk, pv in default_struct["profile"].items():
                        if pk == "createdAt" and not lp.get("createdAt"):
                            lp["createdAt"] = _derive_member_since(loaded)
                        elif pk == "exportPrefs":
                            lp["exportPrefs"] = _normalize_export_prefs(lp.get("exportPrefs"))
                        else:
                            lp.setdefault(pk, copy.deepcopy(pv))
                if not isinstance(loaded.get("settings"), dict):
                    loaded["settings"] = dict(default_settings)
                else:
                    for sk, sv in default_settings.items():
                        loaded["settings"].setdefault(sk, sv)
                raw_nc = loaded["settings"].get("notifCategories")
                norm_nc = copy.deepcopy(default_settings["notifCategories"])
                if isinstance(raw_nc, dict):
                    if "backup" in raw_nc and "backups" not in raw_nc:
                        norm_nc["backups"] = bool(raw_nc["backup"])
                    for nkey in list(norm_nc.keys()):
                        if nkey in raw_nc:
                            norm_nc[nkey] = bool(raw_nc[nkey])
                loaded["settings"]["notifCategories"] = norm_nc
                for g in loaded["games"]:
                    g.setdefault("collections", [])
                    g.setdefault("configPaths", [])
                    g.setdefault("lastBackup", "")
                    g.setdefault("launchArgs", "")
                    g.setdefault("genre", "")
                    g.setdefault("iconUrl", "")
                    g.setdefault("logoUrl", "")
                    g.setdefault("bannerUrl", "")
                    g.setdefault("lastPlayed", "")
                    g.setdefault("notes", "")
                    if not isinstance(g.get("noteTabs"), dict):
                        g["noteTabs"] = {"general": g["notes"], "builds": "", "tips": "", "story": ""}
                    else:
                        g["noteTabs"].setdefault("general", g["notes"])
                        g["noteTabs"].setdefault("builds", "")
                        g["noteTabs"].setdefault("tips", "")
                        g["noteTabs"].setdefault("story", "")
                    g.setdefault("achievements", [])
                    g.setdefault("backupHistory", [])
                    g.setdefault("modLinks", [])
                    g.setdefault("addedAt", "")
                    if not isinstance(g.get("metadata"), dict):
                        g["metadata"] = {}
                    ca = g.get("customArt")
                    if not isinstance(ca, dict):
                        g["customArt"] = {"logo": False, "banner": False, "icon": False}
                    else:
                        ca.setdefault("logo", False)
                        ca.setdefault("banner", False)
                        ca.setdefault("icon", False)
                    if not isinstance(g.get("tags"), list):
                        g["tags"] = []
                    g.setdefault("status", "")
                    g.setdefault("excludeUpdates", False)
                    if not isinstance(g.get("updateInfo"), dict):
                        g["updateInfo"] = {}
                    g.setdefault("installDir", "")
                    g.setdefault("storageBytes", None)
                    if not isinstance(g.get("perfStats"), dict):
                        g["perfStats"] = {}
                loaded["sessions"] = _sanitize_sessions_list(loaded.get("sessions"))
                loaded["settings"]["masteryThresholds"] = _normalize_mastery_thresholds(loaded["settings"].get("masteryThresholds"))
                loaded["settings"]["homePrefs"] = _normalize_home_prefs(loaded["settings"].get("homePrefs"))
                if not isinstance(loaded.get("playNext"), list):
                    loaded["playNext"] = []
                if not isinstance(loaded.get("smartCollections"), list):
                    loaded["smartCollections"] = []
                if not isinstance(loaded.get("history"), list):
                    loaded["history"] = []
                if not isinstance(loaded.get("notifications"), list):
                    loaded["notifications"] = []
                if not isinstance(loaded.get("storageScanCache"), dict):
                    loaded["storageScanCache"] = {"scannedAt": "", "games": {}, "drives": []}
                loaded["windowState"] = _sanitize_window_bounds(loaded.get("windowState"))
                _cached_data = loaded
                try:
                    _data_mtime = os.path.getmtime(DATA_FILE)
                except Exception:
                    pass
                return loaded
        except Exception:
            pass
    _cached_data = default_struct
    return default_struct


def _get_monitor_work_areas():
    """Query visible monitor work areas via Win32 EnumDisplayMonitors."""
    rects = []
    try:
        class _RECT(ctypes.Structure):
            _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long), ("right", ctypes.c_long), ("bottom", ctypes.c_long)]

        class _MONITORINFO(ctypes.Structure):
            _fields_ = [("cbSize", ctypes.c_ulong), ("rcMonitor", _RECT), ("rcWork", _RECT), ("dwFlags", ctypes.c_ulong)]

        MONITORENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(_RECT), ctypes.c_long)

        def _cb(hmon, hdc, lprect, lparam):
            mi = _MONITORINFO()
            mi.cbSize = ctypes.sizeof(_MONITORINFO)
            if ctypes.windll.user32.GetMonitorInfoW(hmon, ctypes.byref(mi)):
                w = mi.rcWork
                rects.append((int(w.left), int(w.top), int(w.right), int(w.bottom)))
            return 1

        ctypes.windll.user32.EnumDisplayMonitors(0, 0, MONITORENUMPROC(_cb), 0)
    except Exception:
        pass
    if not rects:
        try:
            sw = int(ctypes.windll.user32.GetSystemMetrics(0) or 1280)
            sh = int(ctypes.windll.user32.GetSystemMetrics(1) or 820)
            rects.append((0, 0, max(800, sw), max(600, sh)))
        except Exception:
            rects.append((0, 0, 1920, 1080))
    return rects


def _sanitize_window_bounds(raw, min_w=400, min_h=520):
    """Validate stored window geometry against currently attached monitors so it never opens off-screen."""
    def_w, def_h = 1280, 820
    if not isinstance(raw, dict):
        return {"x": None, "y": None, "width": def_w, "height": def_h, "maximized": False}
    try:
        w = max(min_w, min(3840, int(raw.get("width") or def_w)))
    except (TypeError, ValueError):
        w = def_w
    try:
        h = max(min_h, min(2160, int(raw.get("height") or def_h)))
    except (TypeError, ValueError):
        h = def_h
    maximized = bool(raw.get("maximized", False))
    x_raw, y_raw = raw.get("x"), raw.get("y")
    if x_raw is None or y_raw is None:
        return {"x": None, "y": None, "width": w, "height": h, "maximized": maximized}
    try:
        x = int(x_raw)
        y = int(y_raw)
    except (TypeError, ValueError):
        return {"x": None, "y": None, "width": w, "height": h, "maximized": maximized}

    areas = _get_monitor_work_areas()
    # Find a monitor whose work area intersects meaningfully with the saved rectangle
    visible = False
    chosen_area = areas[0]
    for al, at, ar, ab in areas:
        ix = min(x + w, ar) - max(x, al)
        iy = min(y + h, ab) - max(y, at)
        if ix >= 120 and iy >= 80:
            visible = True
            chosen_area = (al, at, ar, ab)
            break
    if not visible:
        al, at, ar, ab = areas[0]
        w = min(w, max(min_w, ar - al))
        h = min(h, max(min_h, ab - at))
        x = al + max(0, (ar - al - w) // 2)
        y = at + max(0, (ab - at - h) // 2)
    else:
        al, at, ar, ab = chosen_area
        w = min(w, max(min_w, ar - al))
        h = min(h, max(min_h, ab - at))
        x = max(al, min(x, ar - min(200, w)))
        y = max(at, min(y, ab - min(120, h)))
    return {"x": x, "y": y, "width": w, "height": h, "maximized": maximized}


def log_history_event(data, event_type, game_id="", game_title="", details="", extra=None):
    """Append an authentic timestamped event to ChronoPlay's local game history."""
    hist = data.setdefault("history", [])
    hist.insert(0, {
        "id": f"ev_{uuid.uuid4().hex[:8]}",
        "type": str(event_type or "event"),
        "gameId": str(game_id or ""),
        "gameTitle": str(game_title or ""),
        "details": str(details or ""),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "extra": extra if isinstance(extra, dict) else {},
    })
    if len(hist) > 2000:
        del hist[2000:]


def _send_windows_balloon_toast(title, message):
    """Best-effort native Win32 tray balloon notification when desktop alerts are enabled."""
    try:
        if _tray_hwnd:
            nid = (_tray_hwnd, 0, win32gui.NIF_INFO, WM_TRAYICON, 0, "ChronoPlay PC", str(message)[:240], 4, str(title)[:60], 0)
            win32gui.Shell_NotifyIcon(win32gui.NIM_MODIFY, nid)
            return True
    except Exception:
        pass
    return False


def push_notification(data, category, title, message, game_id="", dedup_key=""):
    """Record a deduplicated local notification respecting user category & desktop preferences."""
    settings = data.get("settings") or {}
    if not settings.get("notifEnabled", True):
        return False
    cats = settings.get("notifCategories") if isinstance(settings.get("notifCategories"), dict) else {}
    if category in cats and not cats.get(category, True):
        return False
    notifs = data.setdefault("notifications", [])
    if dedup_key and any(n.get("dedupKey") == dedup_key for n in notifs):
        return False
    notifs.insert(0, {
        "id": f"nt_{uuid.uuid4().hex[:8]}",
        "category": category,
        "title": str(title),
        "message": str(message),
        "gameId": str(game_id or ""),
        "dedupKey": str(dedup_key or ""),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "read": False,
    })
    if len(notifs) > 200:
        del notifs[200:]
    if settings.get("notifDesktop", False):
        _send_windows_balloon_toast(title, message)
    return True


def _normalize_home_prefs(raw):
    valid_sections = ["library_random", "continue_playing", "play_next", "gaming_activity"]
    defaults = {
        "featuredGameId": "",
        "hiddenSections": [],
        "sectionOrder": list(valid_sections),
        "limits": {"quickLaunch": 6, "continuePlaying": 4, "playNext": 5},
    }
    if not isinstance(raw, dict):
        return defaults
    order = [x for x in (raw.get("sectionOrder") or []) if x in valid_sections]
    for s in valid_sections:
        if s not in order:
            order.append(s)
    hidden = [x for x in (raw.get("hiddenSections") or []) if x in (valid_sections + ["quick_launch"])]
    lim_in = raw.get("limits") if isinstance(raw.get("limits"), dict) else {}
    def _clamp(val, lo, hi, fb):
        try:
            return max(lo, min(hi, int(val)))
        except (TypeError, ValueError):
            return fb
    return {
        "featuredGameId": str(raw.get("featuredGameId") or "").strip(),
        "hiddenSections": hidden,
        "sectionOrder": order,
        "limits": {
            "quickLaunch": _clamp(lim_in.get("quickLaunch"), 2, 10, 6),
            "continuePlaying": _clamp(lim_in.get("continuePlaying"), 2, 8, 4),
            "playNext": _clamp(lim_in.get("playNext"), 2, 10, 5),
        },
    }


def _normalize_mastery_thresholds(raw):
    defaults = {"bronze": 1.0, "silver": 10.0, "gold": 25.0, "platinum": 50.0, "diamond": 100.0}
    if not isinstance(raw, dict):
        return defaults
    out = {}
    prev = 0.0
    for key in ("bronze", "silver", "gold", "platinum", "diamond"):
        try:
            val = float(raw.get(key, defaults[key]))
        except (TypeError, ValueError):
            val = defaults[key]
        if val <= prev:
            val = max(defaults[key], prev + 1.0)
        out[key] = round(val, 2)
        prev = out[key]
    return out


def _parse_iso_dt(raw):
    s = (raw or "").strip()
    if not s:
        return None
    try:
        if s.endswith("Z"):
            s = s[:-1] + "+00:00"
        dt = datetime.fromisoformat(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except Exception:
        return None


def _sanitize_sessions_list(raw_sessions):
    """Validate timestamps, remove negative/zero/future corrupt records, and deduplicate sessions."""
    if not isinstance(raw_sessions, list):
        return []
    now_ts = time.time()
    seen_ids = set()
    seen_keys = set()
    cleaned = []
    for s in raw_sessions:
        if not isinstance(s, dict):
            continue
        gid = (s.get("gameId") or "").strip()
        if not gid:
            continue
        try:
            dur = int(round(float(s.get("durationSeconds") or 0)))
        except (TypeError, ValueError):
            continue
        if dur <= 0 or dur > 48 * 3600:
            # Guard against corrupt >48h runaway single sessions or empty sessions
            if dur <= 0:
                continue
        st_raw = (s.get("startTime") or "").strip()
        st_dt = _parse_iso_dt(st_raw)
        if not st_dt:
            continue
        st_ts = st_dt.timestamp()
        if st_ts > now_ts + 300:
            continue
        end_raw = (s.get("endTime") or "").strip()
        end_dt = _parse_iso_dt(end_raw) if end_raw else None
        if end_dt and end_dt.timestamp() < st_ts:
            end_raw = ""
        sid = (s.get("id") or "").strip()
        if sid and sid in seen_ids:
            continue
        dedup_key = (gid, st_raw[:19], dur)
        if dedup_key in seen_keys:
            continue
        if sid:
            seen_ids.add(sid)
        seen_keys.add(dedup_key)
        rec = dict(s)
        rec["id"] = sid or f"sess_{uuid.uuid4().hex[:8]}"
        rec["gameId"] = gid
        rec["startTime"] = st_raw
        rec["endTime"] = end_raw
        rec["durationSeconds"] = dur
        rec.setdefault("sessionType", "auto")
        cleaned.append(rec)
    return cleaned


def save_data(data):
    global _cached_data, _data_mtime, _state_rev
    tmp = DATA_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    os.replace(tmp, DATA_FILE)
    _cached_data = data
    _state_rev += 1
    _exe_exists_cache.clear()
    try:
        _data_mtime = os.path.getmtime(DATA_FILE)
    except Exception:
        pass


def _state_rev_bump():
    global _state_rev
    _state_rev += 1

# ---------------------------------------------------------------------------
# IGDB (Metadata) & SteamGridDB (Artwork) Integration + Caching + Identification
# ---------------------------------------------------------------------------

_meta_cache_lock = threading.Lock()
_meta_cache_mem = None
_cred_lock = threading.Lock()
_igdb_token_cache = {"token": "", "expires_at": 0.0, "client_id": ""}
_meta_runtime_status = {
    "igdbLastError": "",
    "igdbLastOkAt": "",
    "sgdbLastError": "",
    "sgdbLastOkAt": "",
}
_META_CACHE_TTL_SEC = 7 * 24 * 3600

_IGDB_CATEGORIES = {
    0: "Main Game",
    1: "DLC / Add-on",
    2: "Expansion",
    3: "Bundle",
    4: "Standalone Expansion",
    5: "Mod",
    6: "Episode",
    7: "Season",
    8: "Remake",
    9: "Remaster",
    10: "Expanded Game",
    11: "Port",
    12: "Fork",
    13: "Pack",
    14: "Update",
}

_IGDB_WEBSITE_LABELS = {
    1: "Official",
    2: "Wikia",
    3: "Wikipedia",
    4: "Facebook",
    5: "Twitter / X",
    6: "Twitch",
    8: "Instagram",
    9: "YouTube",
    13: "Steam",
    14: "Reddit",
    15: "Itch.io",
    16: "Epic Games",
    17: "GOG",
    18: "Discord",
}

_GENERIC_FOLDER_NAMES = {
    "bin", "binaries", "win64", "win32", "x64", "x86", "shipping", "retail",
    "release", "game", "games", "content", "system", "data", "launcher",
    "steamapps", "common", "program files", "program files (x86)", "epic games",
    "gog galaxy", "xboxgames", "client", "build", "app", "application",
}

_NOISE_EXE_STEMS = {
    "game", "launcher", "start", "play", "client", "main", "shipping", "win64",
    "win32", "bootstrap", "bootstrapper", "unins000", "crashhandler", "updater",
    "setup", "install", "dxsetup", "redist", "vc_redist", "eac", "be",
}


def _mask_secret(val):
    s = (val or "").strip()
    if not s:
        return ""
    if len(s) <= 6:
        return "*" * len(s)
    return s[:3] + ("*" * min(8, len(s) - 5)) + s[-2:]


def _load_api_credentials():
    """Load IGDB and SteamGridDB credentials from env vars or local AppData config.
    Never reads or writes secrets inside chronoplay_pc_data.json."""
    with _cred_lock:
        file_cfg = {}
        if os.path.exists(CREDENTIALS_FILE):
            try:
                with open(CREDENTIALS_FILE, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                if isinstance(loaded, dict):
                    file_cfg = loaded
            except Exception:
                file_cfg = {}

        env_cid = (os.environ.get("IGDB_CLIENT_ID") or "").strip()
        env_csec = (os.environ.get("IGDB_CLIENT_SECRET") or "").strip()
        env_skey = (os.environ.get("STEAMGRIDDB_API_KEY") or "").strip()

        f_cid = str(file_cfg.get("igdb_client_id") or "").strip()
        f_csec = str(file_cfg.get("igdb_client_secret") or "").strip()
        f_skey = str(file_cfg.get("steamgriddb_api_key") or "").strip()

        cid = env_cid or f_cid
        csec = env_csec or f_csec
        skey = env_skey or f_skey

        igdb_source = "env" if (env_cid and env_csec) else ("file" if (f_cid and f_csec) else "none")
        if env_cid and f_csec and not env_csec:
            igdb_source = "env+file"
        sgdb_source = "env" if env_skey else ("file" if f_skey else "none")

        return {
            "igdb_client_id": cid,
            "igdb_client_secret": csec,
            "steamgriddb_api_key": skey,
            "igdb_source": igdb_source,
            "sgdb_source": sgdb_source,
        }


def _save_api_credentials(
    igdb_client_id=None,
    igdb_client_secret=None,
    steamgriddb_api_key=None,
    clear_igdb=False,
    clear_sgdb=False,
):
    """Persist user-configured API credentials strictly in AppData (excluded from repo/export)."""
    with _cred_lock:
        os.makedirs(USER_CFG_DIR, exist_ok=True)
        cfg = {}
        if os.path.exists(CREDENTIALS_FILE):
            try:
                with open(CREDENTIALS_FILE, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                if isinstance(loaded, dict):
                    cfg = loaded
            except Exception:
                cfg = {}

        if clear_igdb:
            cfg.pop("igdb_client_id", None)
            cfg.pop("igdb_client_secret", None)
            _igdb_token_cache.update({"token": "", "expires_at": 0.0, "client_id": ""})
        else:
            if igdb_client_id is not None and str(igdb_client_id).strip():
                cfg["igdb_client_id"] = str(igdb_client_id).strip()
                _igdb_token_cache.update({"token": "", "expires_at": 0.0, "client_id": ""})
            if igdb_client_secret is not None and str(igdb_client_secret).strip():
                cfg["igdb_client_secret"] = str(igdb_client_secret).strip()
                _igdb_token_cache.update({"token": "", "expires_at": 0.0, "client_id": ""})

        if clear_sgdb:
            cfg.pop("steamgriddb_api_key", None)
        elif steamgriddb_api_key is not None and str(steamgriddb_api_key).strip():
            cfg["steamgriddb_api_key"] = str(steamgriddb_api_key).strip()

        tmp = CREDENTIALS_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2)
        os.replace(tmp, CREDENTIALS_FILE)
        try:
            os.chmod(CREDENTIALS_FILE, 0o600)
        except Exception:
            pass
    if clear_igdb or (igdb_client_id or igdb_client_secret):
        _meta_runtime_status["igdbLastError"] = ""
    if clear_sgdb or steamgriddb_api_key:
        _meta_runtime_status["sgdbLastError"] = ""
    return _get_metadata_service_status()


def _load_meta_cache():
    global _meta_cache_mem
    with _meta_cache_lock:
        if _meta_cache_mem is not None:
            return _meta_cache_mem
        base = {"igdb_search": {}, "igdb_games": {}, "sgdb_search": {}, "sgdb_art": {}}
        if os.path.exists(META_CACHE_FILE):
            try:
                with open(META_CACHE_FILE, "r", encoding="utf-8") as f:
                    raw = json.load(f)
                if isinstance(raw, dict):
                    for k in base:
                        if isinstance(raw.get(k), dict):
                            base[k] = raw[k]
            except Exception:
                pass
        _meta_cache_mem = base
        return _meta_cache_mem


_MAX_META_BUCKET = 400


def _save_meta_cache():
    cache = _load_meta_cache()
    with _meta_cache_lock:
        try:
            for bucket in ("igdb_search", "igdb_games", "sgdb_search", "sgdb_art"):
                b = cache.get(bucket)
                if isinstance(b, dict) and len(b) > _MAX_META_BUCKET:
                    sorted_keys = sorted(
                        b.keys(),
                        key=lambda k: float((b.get(k) or {}).get("ts") or 0.0),
                        reverse=True,
                    )
                    cache[bucket] = {k: b[k] for k in sorted_keys[:_MAX_META_BUCKET]}
            tmp = META_CACHE_FILE + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(cache, f, separators=(",", ":"))
            os.replace(tmp, META_CACHE_FILE)
        except Exception:
            pass


def _clear_meta_cache():
    global _meta_cache_mem
    with _meta_cache_lock:
        _meta_cache_mem = {"igdb_search": {}, "igdb_games": {}, "sgdb_search": {}, "sgdb_art": {}}
        try:
            if os.path.exists(META_CACHE_FILE):
                os.remove(META_CACHE_FILE)
        except Exception:
            pass
    return True


def _get_metadata_service_status():
    creds = _load_api_credentials()
    cache = _load_meta_cache()
    cache_entries = sum(len(cache.get(k) or {}) for k in ("igdb_search", "igdb_games", "sgdb_search", "sgdb_art"))
    return {
        "igdbConfigured": bool(creds["igdb_client_id"] and creds["igdb_client_secret"]),
        "igdbSource": creds["igdb_source"],
        "igdbClientIdPreview": _mask_secret(creds["igdb_client_id"]),
        "igdbLastError": _meta_runtime_status["igdbLastError"],
        "igdbLastOkAt": _meta_runtime_status["igdbLastOkAt"],
        "sgdbConfigured": bool(creds["steamgriddb_api_key"]),
        "sgdbSource": creds["sgdb_source"],
        "sgdbKeyPreview": _mask_secret(creds["steamgriddb_api_key"]),
        "sgdbLastError": _meta_runtime_status["sgdbLastError"],
        "sgdbLastOkAt": _meta_runtime_status["sgdbLastOkAt"],
        "cacheEntries": cache_entries,
        "credentialsFile": CREDENTIALS_FILE,
    }


def _download_cached_asset(url, prefix="art", offline_only=False):
    """Download an artwork URL into ASSETS_DIR deduplicated by URL SHA-1 hash."""
    u = (url or "").strip()
    if not u:
        return ""
    if u.startswith("/assets/"):
        return u
    if not u.startswith(("http://", "https://")):
        return u
    os.makedirs(ASSETS_DIR, exist_ok=True)
    digest = hashlib.sha1(u.encode("utf-8")).hexdigest()[:16]
    parsed_path = urllib.parse.urlparse(u).path
    ext = os.path.splitext(parsed_path)[1].lower()
    if ext not in (".png", ".jpg", ".jpeg", ".webp", ".ico", ".gif"):
        ext = ".jpg"
    fname = f"{prefix}_{digest}{ext}"
    target = os.path.join(ASSETS_DIR, fname)
    if os.path.isfile(target) and os.path.getsize(target) > 128:
        return f"/assets/{fname}"
    if offline_only or (load_data().get("settings") or {}).get("offlineMode"):
        return u
    try:
        resp = requests.get(u, timeout=8, headers={"User-Agent": "ChronoPlay/2.6"})
        if resp.status_code == 200 and resp.content and len(resp.content) > 128:
            ctype = (resp.headers.get("Content-Type") or "").lower()
            if "png" in ctype:
                ext = ".png"
            elif "webp" in ctype:
                ext = ".webp"
            elif "icon" in ctype or "x-icon" in ctype:
                ext = ".ico"
            elif "jpeg" in ctype or "jpg" in ctype:
                ext = ".jpg"
            fname = f"{prefix}_{digest}{ext}"
            target = os.path.join(ASSETS_DIR, fname)
            tmp = target + ".tmp"
            with open(tmp, "wb") as f:
                f.write(resp.content)
            os.replace(tmp, target)
            return f"/assets/{fname}"
    except Exception:
        pass
    return u


def _clean_title_tokens(raw):
    s = (raw or "").strip()
    if not s:
        return ""
    s = os.path.splitext(s)[0] if s.lower().endswith(".exe") else s
    # Remove common executable/edition suffixes & architecture tags
    s = re.sub(
        r"[-_.\s]*(win64|win32|x64|x86|amd64|shipping|dx11|dx12|vulkan|retail|final|gog|steam|epic|repack)$",
        "",
        s,
        flags=re.IGNORECASE,
    )
    s = re.sub(r"[-_.\s]*(win64|win32|shipping)$", "", s, flags=re.IGNORECASE)
    s = re.sub(r"[\[\(][^\]\)]*(?:win64|win32|x64|dx11|dx12|v\d+[^\]\)]*)[\]\)]", " ", s, flags=re.IGNORECASE)
    s = re.sub(r"([a-z])([A-Z])", r"\1 \2", s)
    s = re.sub(r"([A-Za-z])(\d)", r"\1 \2", s)
    s = re.sub(r"[_\.]+", " ", s)
    s = re.sub(r"\s{2,}", " ", s).strip(" -_")
    return s


def _normalize_game_query(raw_title="", exe_path="", exe_name=""):
    """Derive primary clean search query and ordered fallback query hints from local metadata."""
    candidates = []

    def _add(val):
        cleaned = _clean_title_tokens(val)
        if cleaned and len(cleaned) >= 2 and cleaned.lower() not in [c.lower() for c in candidates]:
            candidates.append(cleaned)

    t_clean = (raw_title or "").strip()
    if t_clean and not t_clean.lower().endswith(".exe"):
        _add(t_clean)
    else:
        _add(t_clean)

    # Walk parent folders of exe_path up to 3 levels skipping generic launcher subfolders
    path_str = (exe_path or "").strip()
    if path_str and not path_str.startswith(("steam://", "com.epicgames.launcher://", "ms-windows-store://")):
        norm = os.path.normpath(path_str)
        cur = os.path.dirname(norm)
        for _ in range(3):
            base = os.path.basename(cur)
            if not base or len(base) <= 2 or ":" in base:
                break
            if base.lower() not in _GENERIC_FOLDER_NAMES:
                _add(base)
                break
            cur = os.path.dirname(cur)

    stem_src = exe_name or (os.path.basename(path_str) if path_str else "")
    stem = os.path.splitext(os.path.basename(stem_src))[0]
    if stem and stem.lower() not in _NOISE_EXE_STEMS:
        _add(stem)

    if not candidates and t_clean:
        candidates.append(t_clean)

    primary = candidates[0] if candidates else ""
    return primary, candidates


def _norm_compare(text):
    s = re.sub(r"['\":!\?\.,\-_/\\&]+", " ", (text or "").lower())
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _score_title_match(query_variants, candidate_name):
    cand_norm = _norm_compare(candidate_name)
    if not cand_norm:
        return 0.0
    best = 0.0
    cand_nums = re.findall(r"\b\d+\b", cand_norm)
    for q in query_variants or []:
        qn = _norm_compare(q)
        if not qn:
            continue
        if qn == cand_norm:
            return 1.0
        ratio = difflib.SequenceMatcher(None, qn, cand_norm).ratio()
        q_tokens = set(qn.split())
        c_tokens = set(cand_norm.split())
        overlap = len(q_tokens & c_tokens) / max(len(q_tokens | c_tokens), 1)
        score = max(ratio, overlap * 0.96)
        q_nums = re.findall(r"\b\d+\b", qn)
        # Penalize mismatched sequel numbers so sequels are not misidentified silently
        if (q_nums or cand_nums) and q_nums != cand_nums:
            score *= 0.65
        if score > best:
            best = score
    return round(best, 4)


def _select_confident_match(query_variants, results):
    """Pick the best result ONLY if identification is clearly confident; otherwise surface choices."""
    if not results:
        return None, 0.0, False, "no_results"
    scored = []
    for r in results:
        s = _score_title_match(query_variants, r.get("name") or r.get("title") or "")
        scored.append((s, r))
    scored.sort(key=lambda x: x[0], reverse=True)
    top_score, top_item = scored[0]
    second_score = scored[1][0] if len(scored) > 1 else 0.0

    # Exact or near-exact unambiguous match
    if top_score >= 0.95 and (len(scored) == 1 or second_score < 0.94):
        return top_item, top_score, True, "exact_match"
    if top_score >= 0.86 and (top_score - second_score) >= 0.08:
        return top_item, top_score, True, "high_confidence"
    if len(scored) == 1 and top_score >= 0.80:
        return top_item, top_score, True, "single_strong_match"
    return top_item, top_score, False, "ambiguous_or_low_confidence"


def _get_igdb_token(force_refresh=False):
    creds = _load_api_credentials()
    cid = creds["igdb_client_id"]
    csec = creds["igdb_client_secret"]
    if not cid or not csec:
        err = "IGDB credentials not configured (set IGDB Client ID & Secret in Settings -> Library)."
        _meta_runtime_status["igdbLastError"] = err
        return None, "", err

    now = time.time()
    if (
        not force_refresh
        and _igdb_token_cache["token"]
        and _igdb_token_cache["client_id"] == cid
        and _igdb_token_cache["expires_at"] > now + 60
    ):
        return _igdb_token_cache["token"], cid, ""

    try:
        resp = requests.post(
            "https://id.twitch.tv/oauth2/token",
            data={
                "client_id": cid,
                "client_secret": csec,
                "grant_type": "client_credentials",
            },
            timeout=6,
        )
        if resp.status_code != 200:
            err = f"Twitch OAuth error ({resp.status_code}): check IGDB Client ID / Secret."
            _meta_runtime_status["igdbLastError"] = err
            return None, cid, err
        payload = resp.json()
        tok = payload.get("access_token") or ""
        exp = float(payload.get("expires_in") or 3600)
        if not tok:
            err = "Twitch OAuth response missing access_token."
            _meta_runtime_status["igdbLastError"] = err
            return None, cid, err
        _igdb_token_cache.update({"token": tok, "expires_at": now + exp, "client_id": cid})
        _meta_runtime_status["igdbLastError"] = ""
        return tok, cid, ""
    except Exception as e:
        err = f"IGDB authentication network error: {e}"
        _meta_runtime_status["igdbLastError"] = err
        return None, cid, err


def _igdb_post(endpoint, body_query, retry_auth=True):
    if (load_data().get("settings") or {}).get("offlineMode"):
        return None, "Offline Mode is active."
    tok, cid, err = _get_igdb_token()
    if not tok:
        return None, err
    url = f"https://api.igdb.com/v4/{endpoint.lstrip('/')}"
    headers = {
        "Client-ID": cid,
        "Authorization": f"Bearer {tok}",
        "Accept": "application/json",
        "Content-Type": "text/plain",
    }
    try:
        r = requests.post(url, data=body_query.encode("utf-8"), headers=headers, timeout=8)
        if r.status_code == 401 and retry_auth:
            _igdb_token_cache["token"] = ""
            return _igdb_post(endpoint, body_query, retry_auth=False)
        if r.status_code == 429:
            err = "IGDB rate limit reached (429). Please retry in a moment."
            _meta_runtime_status["igdbLastError"] = err
            return None, err
        if r.status_code != 200:
            err = f"IGDB API error ({r.status_code})."
            _meta_runtime_status["igdbLastError"] = err
            return None, err
        data = r.json()
        if not isinstance(data, list):
            err = "Malformed IGDB API response."
            _meta_runtime_status["igdbLastError"] = err
            return None, err
        _meta_runtime_status["igdbLastError"] = ""
        _meta_runtime_status["igdbLastOkAt"] = datetime.now().strftime("%Y-%m-%d %H:%M")
        return data, ""
    except Exception as e:
        err = f"IGDB request failed: {e}"
        _meta_runtime_status["igdbLastError"] = err
        return None, err


def _format_igdb_game(raw):
    if not isinstance(raw, dict):
        return None
    gid = raw.get("id")
    name = (raw.get("name") or "").strip()
    if not gid or not name:
        return None

    release_date = ""
    ts = raw.get("first_release_date")
    if isinstance(ts, (int, float)):
        try:
            release_date = datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%d")
        except Exception:
            release_date = ""

    genres = [g.get("name") for g in (raw.get("genres") or []) if isinstance(g, dict) and g.get("name")]
    platforms = [p.get("name") for p in (raw.get("platforms") or []) if isinstance(p, dict) and p.get("name")]

    devs, pubs = [], []
    for ic in raw.get("involved_companies") or []:
        if not isinstance(ic, dict):
            continue
        cname = ((ic.get("company") or {}).get("name") or "").strip()
        if not cname:
            continue
        if ic.get("developer") and cname not in devs:
            devs.append(cname)
        if ic.get("publisher") and cname not in pubs:
            pubs.append(cname)

    gtype_obj = raw.get("game_type") if isinstance(raw.get("game_type"), dict) else {}
    category_label = (gtype_obj.get("type") or "").strip()
    if not category_label and raw.get("category") is not None:
        category_label = _IGDB_CATEGORIES.get(raw.get("category"), "")

    franchises = []
    for fr in raw.get("franchises") or []:
        if isinstance(fr, dict) and fr.get("name") and fr["name"] not in franchises:
            franchises.append(fr["name"])
    coll = raw.get("collection")
    if isinstance(coll, dict) and coll.get("name") and coll["name"] not in franchises:
        franchises.append(coll["name"])
    for c in raw.get("collections") or []:
        if isinstance(c, dict) and c.get("name") and c["name"] not in franchises:
            franchises.append(c["name"])

    cover_id = ((raw.get("cover") or {}).get("image_id") or "").strip()
    cover_url = f"https://images.igdb.com/igdb/image/upload/t_cover_big_2x/{cover_id}.jpg" if cover_id else ""

    screenshots = []
    for sc in (raw.get("screenshots") or [])[:8]:
        sid = (sc.get("image_id") or "").strip() if isinstance(sc, dict) else ""
        if sid:
            screenshots.append(f"https://images.igdb.com/igdb/image/upload/t_screenshot_big/{sid}.jpg")

    websites = []
    seen_urls = set()
    for w in raw.get("websites") or []:
        if not isinstance(w, dict):
            continue
        wu = (w.get("url") or "").strip()
        if not wu or wu in seen_urls or not wu.startswith(("http://", "https://")):
            continue
        seen_urls.add(wu)
        label = _IGDB_WEBSITE_LABELS.get(w.get("category"), "Website")
        websites.append({"label": label, "url": wu})

    raw_rating = raw.get("total_rating") if raw.get("total_rating") is not None else raw.get("rating")
    rating = round(float(raw_rating)) if isinstance(raw_rating, (int, float)) else None

    return {
        "source": "IGDB",
        "igdbId": gid,
        "title": name,
        "summary": (raw.get("summary") or "").strip(),
        "releaseDate": release_date,
        "genres": genres,
        "developers": devs,
        "publishers": pubs,
        "category": category_label,
        "platforms": platforms,
        "rating": rating,
        "franchise": ", ".join(franchises),
        "websites": websites[:6],
        "coverUrl": cover_url,
        "screenshots": screenshots,
        "retrievedAt": datetime.now().strftime("%Y-%m-%d %H:%M"),
    }


_IGDB_FIELDS = (
    "fields id,name,summary,first_release_date,category,game_type.type,"
    "rating,total_rating,genres.name,platforms.name,"
    "involved_companies.developer,involved_companies.publisher,involved_companies.company.name,"
    "cover.image_id,screenshots.image_id,franchises.name,collection.name,collections.name,"
    "websites.url,websites.category;"
)


def igdb_search_games(query, limit=10, force_refresh=False):
    q = (query or "").strip()
    if not q:
        return {"ok": False, "results": [], "error": "Enter a game title to search."}

    cache = _load_meta_cache()
    ckey = q.lower()
    cached = (cache.get("igdb_search") or {}).get(ckey)
    now = time.time()
    offline = bool((load_data().get("settings") or {}).get("offlineMode"))

    if cached and not force_refresh and (offline or ((now - cached.get("ts", 0)) < _META_CACHE_TTL_SEC and cached.get("limit", 0) >= int(limit))):
        return {"ok": True, "results": (cached.get("results") or [])[:int(limit)], "cached": True, "error": ""}

    if offline:
        return {"ok": False, "results": [], "error": "Offline Mode is active and no cached IGDB results were found."}

    escaped = q.replace('"', '\\"')
    apicalypse = f'search "{escaped}"; {_IGDB_FIELDS} limit {min(int(limit), 20)};'
    rows, err = _igdb_post("games", apicalypse)
    if err:
        if cached:
            return {"ok": True, "results": (cached.get("results") or [])[:int(limit)], "cached": True, "error": err}
        return {"ok": False, "results": [], "error": err}

    formatted = [item for item in (_format_igdb_game(r) for r in rows) if item]
    with _meta_cache_lock:
        cache["igdb_search"][ckey] = {"ts": now, "limit": int(limit), "results": formatted}
        for item in formatted:
            cache["igdb_games"][str(item["igdbId"])] = {"ts": now, "item": item}
    _save_meta_cache()
    return {"ok": True, "results": formatted, "cached": False, "error": ""}


def igdb_get_game(igdb_id, force_refresh=False):
    key = str(igdb_id or "").strip()
    if not key.isdigit():
        return None, "Invalid IGDB game ID."
    cache = _load_meta_cache()
    cached = (cache.get("igdb_games") or {}).get(key)
    now = time.time()
    offline = bool((load_data().get("settings") or {}).get("offlineMode"))

    if cached and not force_refresh and (offline or (now - cached.get("ts", 0)) < _META_CACHE_TTL_SEC):
        return cached.get("item"), ""

    if offline:
        return (cached.get("item") if cached else None), "Offline Mode is active."

    rows, err = _igdb_post("games", f"{_IGDB_FIELDS} where id = {key}; limit 1;")
    if err or not rows:
        return (cached.get("item") if cached else None), (err or "Game not found on IGDB.")

    item = _format_igdb_game(rows[0])
    if item:
        with _meta_cache_lock:
            cache["igdb_games"][key] = {"ts": now, "item": item}
        _save_meta_cache()
    return item, ""


def _sgdb_get(path, params=None):
    if (load_data().get("settings") or {}).get("offlineMode"):
        return None, "Offline Mode is active."
    creds = _load_api_credentials()
    key = creds["steamgriddb_api_key"]
    if not key:
        err = "SteamGridDB API key not configured (set in Settings -> Library)."
        _meta_runtime_status["sgdbLastError"] = err
        return None, err

    url = f"https://www.steamgriddb.com/api/v2/{path.lstrip('/')}"
    try:
        r = requests.get(
            url,
            params=params or {},
            headers={"Authorization": f"Bearer {key}", "Accept": "application/json"},
            timeout=8,
        )
        if r.status_code in (401, 403):
            err = f"SteamGridDB auth error ({r.status_code}): check API key."
            _meta_runtime_status["sgdbLastError"] = err
            return None, err
        if r.status_code == 429:
            err = "SteamGridDB rate limit reached (429). Please wait and retry."
            _meta_runtime_status["sgdbLastError"] = err
            return None, err
        if r.status_code != 200:
            err = f"SteamGridDB API error ({r.status_code})."
            _meta_runtime_status["sgdbLastError"] = err
            return None, err
        payload = r.json()
        if not isinstance(payload, dict) or not payload.get("success", False):
            errs = payload.get("errors") if isinstance(payload, dict) else None
            err = ", ".join(errs) if errs else "SteamGridDB returned an unsuccessful response."
            _meta_runtime_status["sgdbLastError"] = err
            return None, err
        _meta_runtime_status["sgdbLastError"] = ""
        _meta_runtime_status["sgdbLastOkAt"] = datetime.now().strftime("%Y-%m-%d %H:%M")
        return payload.get("data"), ""
    except Exception as e:
        err = f"SteamGridDB request failed: {e}"
        _meta_runtime_status["sgdbLastError"] = err
        return None, err


def sgdb_search_games(query="", steam_appid="", force_refresh=False):
    q = (query or "").strip()
    appid = str(steam_appid or "").strip()
    cache = _load_meta_cache()
    ckey = f"{q.lower()}|{appid}"
    cached = (cache.get("sgdb_search") or {}).get(ckey)
    now = time.time()
    offline = bool((load_data().get("settings") or {}).get("offlineMode"))

    if cached and not force_refresh and (offline or (now - cached.get("ts", 0)) < _META_CACHE_TTL_SEC):
        return {"ok": True, "results": cached.get("results") or [], "cached": True, "error": ""}

    if offline:
        return {"ok": False, "results": [], "error": "Offline Mode is active."}

    results = []
    last_err = ""
    if appid.isdigit():
        data, err = _sgdb_get(f"games/steam/{appid}")
        if err:
            last_err = err
        elif isinstance(data, dict) and data.get("id"):
            results.append({"id": data["id"], "name": data.get("name", ""), "verified": data.get("verified", False)})

    if q:
        data, err = _sgdb_get(f"search/autocomplete/{urllib.parse.quote(q)}")
        if err:
            last_err = err
        elif isinstance(data, list):
            seen = {r["id"] for r in results}
            for item in data:
                if isinstance(item, dict) and item.get("id") and item["id"] not in seen:
                    seen.add(item["id"])
                    results.append({
                        "id": item["id"],
                        "name": item.get("name", ""),
                        "verified": bool(item.get("verified", False)),
                    })

    if results:
        with _meta_cache_lock:
            cache["sgdb_search"][ckey] = {"ts": now, "results": results}
        _save_meta_cache()
        return {"ok": True, "results": results, "cached": False, "error": ""}

    return {"ok": not bool(last_err), "results": [], "error": last_err}


def sgdb_get_artwork(sgdb_game_id, styles=None, dimensions=None, force_refresh=False):
    gid = str(sgdb_game_id or "").strip()
    if not gid.isdigit():
        return {"ok": False, "artwork": {}, "error": "Invalid SteamGridDB game ID."}

    cache = _load_meta_cache()
    ckey = f"{gid}|{styles or ''}|{dimensions or ''}"
    cached = (cache.get("sgdb_art") or {}).get(ckey)
    now = time.time()
    offline = bool((load_data().get("settings") or {}).get("offlineMode"))

    if cached and not force_refresh and (offline or (now - cached.get("ts", 0)) < _META_CACHE_TTL_SEC):
        return {"ok": True, "artwork": cached.get("artwork") or {}, "cached": True, "error": ""}

    if offline:
        return {"ok": False, "artwork": {}, "error": "Offline Mode is active."}

    params = {"nsfw": "false", "humor": "false", "epilepsy": "false"}
    if styles:
        params["styles"] = styles
    if dimensions:
        params["dimensions"] = dimensions

    buckets = {"grid": [], "vertical_cover": [], "hero": [], "logo": [], "icon": []}
    errors = []

    def _norm_item(raw, default_kind):
        url = (raw.get("url") or "").strip()
        if not url:
            return None
        w = int(raw.get("width") or 0)
        h = int(raw.get("height") or 0)
        kind = default_kind
        if default_kind == "grid" and w > 0 and h > 0 and (w / float(h)) < 0.9:
            kind = "vertical_cover"
        return {
            "id": raw.get("id"),
            "type": kind,
            "url": url,
            "thumb": (raw.get("thumb") or url).strip(),
            "width": w,
            "height": h,
            "style": raw.get("style") or "",
            "mime": raw.get("mime") or "",
            "author": ((raw.get("author") or {}).get("name") or ""),
            "orientation": "portrait" if (h > w and w > 0) else ("square" if w == h and w > 0 else "landscape"),
        }

    for ep, default_kind in (("grids", "grid"), ("heroes", "hero"), ("logos", "logo"), ("icons", "icon")):
        ep_params = dict(params)
        if ep != "grids" and "dimensions" in ep_params:
            ep_params.pop("dimensions", None)
        data, err = _sgdb_get(f"{ep}/game/{gid}", params=ep_params)
        if err:
            errors.append(err)
            continue
        if isinstance(data, list):
            for raw in data[:32]:
                if not isinstance(raw, dict):
                    continue
                norm = _norm_item(raw, default_kind)
                if norm:
                    buckets[norm["type"]].append(norm)

    if any(buckets.values()):
        with _meta_cache_lock:
            cache["sgdb_art"][ckey] = {"ts": now, "artwork": buckets}
        _save_meta_cache()
        return {"ok": True, "artwork": buckets, "cached": False, "error": errors[0] if errors else ""}

    return {"ok": False, "artwork": buckets, "error": errors[0] if errors else "No SteamGridDB artwork found."}


def _extract_steam_appid(game_or_path):
    if isinstance(game_or_path, dict):
        src = game_or_path.get("launchPath") or game_or_path.get("exePath") or ""
        lu = game_or_path.get("logoUrl") or ""
        m = re.search(r"steam://rungameid/(\d+)", src, re.IGNORECASE)
        if m:
            return m.group(1)
        m2 = re.search(r"/steam/apps/(\d+)/", lu)
        if m2:
            return m2.group(1)
        return ""
    m = re.search(r"steam://rungameid/(\d+)", str(game_or_path or ""), re.IGNORECASE)
    return m.group(1) if m else ""


def _apply_igdb_metadata_to_game(game, meta, artwork=None, force_art=False, cache_assets=True):
    """Apply IGDB metadata and optional artwork to a game while preserving user settings & custom art."""
    if not isinstance(game, dict) or not isinstance(meta, dict):
        return False
    game.setdefault("metadata", {})
    ca = game.get("customArt")
    if not isinstance(ca, dict):
        ca = {"logo": False, "banner": False, "icon": False}
        game["customArt"] = ca

    clean_meta = dict(meta)
    clean_meta["source"] = meta.get("source") or "IGDB"
    clean_meta["retrievedAt"] = meta.get("retrievedAt") or datetime.now().strftime("%Y-%m-%d %H:%M")

    # Deduplicate and cache IGDB cover & top screenshots locally when downloaded
    if cache_assets and clean_meta.get("coverUrl"):
        clean_meta["coverUrl"] = _download_cached_asset(clean_meta["coverUrl"], prefix="igdb_cov")
    if cache_assets and clean_meta.get("screenshots"):
        cached_shots = []
        for idx, su in enumerate(clean_meta["screenshots"][:8]):
            cached_shots.append(_download_cached_asset(su, prefix="igdb_ss") if idx < 4 else su)
        clean_meta["screenshots"] = cached_shots

    prev_sgdb_id = (game.get("metadata") or {}).get("sgdbId")
    if artwork and artwork.get("sgdbId"):
        clean_meta["sgdbId"] = artwork["sgdbId"]
    elif prev_sgdb_id and not clean_meta.get("sgdbId"):
        clean_meta["sgdbId"] = prev_sgdb_id

    game["metadata"] = clean_meta

    # Fill genre cleanly only when missing/Unknown or still unmodified
    genres = clean_meta.get("genres") or []
    if genres and (not game.get("genre") or game.get("genre") in ("Uncategorized", "Unknown")):
        game["genre"] = ", ".join(genres[:2])

    # Determine candidate artwork URLs without ever overwriting customArt unless force_art=True
    best_grid = ""
    best_hero = ""
    best_icon = ""
    best_art_logo = ""
    if isinstance(artwork, dict):
        buckets = artwork.get("artwork") or {}
        if buckets.get("grid"):
            best_grid = buckets["grid"][0].get("url", "")
        elif buckets.get("vertical_cover"):
            best_grid = buckets["vertical_cover"][0].get("url", "")
        if buckets.get("hero"):
            best_hero = buckets["hero"][0].get("url", "")
        if buckets.get("icon"):
            best_icon = buckets["icon"][0].get("url", "")
        if buckets.get("logo"):
            best_art_logo = buckets["logo"][0].get("url", "")

    if not best_grid:
        best_grid = clean_meta.get("coverUrl") or ""
    if not best_hero and clean_meta.get("screenshots"):
        best_hero = clean_meta["screenshots"][0]

    if best_grid and (force_art or (not ca.get("logo") and not game.get("logoUrl"))):
        game["logoUrl"] = _download_cached_asset(best_grid, prefix="grid") if cache_assets else best_grid
        if force_art:
            ca["logo"] = False

    if best_hero and (force_art or (not ca.get("banner") and not game.get("bannerUrl"))):
        game["bannerUrl"] = _download_cached_asset(best_hero, prefix="hero") if cache_assets else best_hero
        if force_art:
            ca["banner"] = False

    if best_icon and (force_art or (not ca.get("icon") and not game.get("iconUrl"))):
        game["iconUrl"] = _download_cached_asset(best_icon, prefix="icon") if cache_assets else best_icon
        if force_art:
            ca["icon"] = False
    elif not game.get("iconUrl") and not ca.get("icon") and clean_meta.get("coverUrl"):
        game["iconUrl"] = _download_cached_asset(clean_meta["coverUrl"], prefix="icon") if cache_assets else clean_meta["coverUrl"]

    if best_art_logo and (force_art or not clean_meta.get("artLogoUrl")):
        clean_meta["artLogoUrl"] = _download_cached_asset(best_art_logo, prefix="artlogo") if cache_assets else best_art_logo

    return True


def identify_and_fetch_game(raw_title="", exe_path="", exe_name="", fetch_art=True, force_refresh=False):
    """Smartly identify a game using normalized exe/folder hints against IGDB + SteamGridDB.
    Returns structured status without silently assigning ambiguous matches."""
    settings = load_data().get("settings") or {}
    if settings.get("offlineMode") and not force_refresh:
        return {"status": "offline", "confident": False, "query": raw_title, "metadata": None, "candidates": [], "artwork": None}

    primary, variants = _normalize_game_query(raw_title=raw_title, exe_path=exe_path, exe_name=exe_name)
    if not primary:
        return {"status": "empty_query", "confident": False, "query": "", "metadata": None, "candidates": [], "artwork": None}

    enable_igdb = settings.get("enableIgdbMeta", True)
    enable_sgdb = settings.get("enableSgdbArt", True)
    creds = _load_api_credentials()

    best_meta = None
    candidates = []
    confident = False
    reason = "no_provider"
    igdb_err = ""

    if enable_igdb and creds["igdb_client_id"] and creds["igdb_client_secret"]:
        for q in variants[:2]:
            res = igdb_search_games(q, limit=8, force_refresh=force_refresh)
            if not res.get("ok"):
                igdb_err = res.get("error") or ""
                continue
            rows = res.get("results") or []
            if rows:
                candidates = rows
                picked, score, is_conf, rsn = _select_confident_match(variants, rows)
                if is_conf and picked:
                    best_meta = picked
                    confident = True
                    reason = rsn
                    break
                reason = rsn
                break
    elif enable_igdb:
        reason = "igdb_unconfigured"

    art_bundle = None
    if fetch_art and enable_sgdb and creds["steamgriddb_api_key"]:
        art_query = (best_meta["title"] if best_meta else primary)
        steam_appid = _extract_steam_appid(exe_path)
        s_res = sgdb_search_games(query=art_query, steam_appid=steam_appid, force_refresh=force_refresh)
        if s_res.get("ok") and s_res.get("results"):
            sg_match, _, sg_conf, _ = _select_confident_match([art_query], s_res["results"])
            chosen_sg = sg_match if (sg_conf or best_meta) else None
            if chosen_sg:
                a_res = sgdb_get_artwork(chosen_sg["id"], force_refresh=force_refresh)
                if a_res.get("ok"):
                    art_bundle = {"sgdbId": chosen_sg["id"], "sgdbName": chosen_sg["name"], "artwork": a_res["artwork"]}

    return {
        "status": "matched" if confident else ("needs_selection" if candidates else ("unconfigured" if reason == "igdb_unconfigured" else "not_found")),
        "confident": confident,
        "reason": reason,
        "query": primary,
        "variants": variants,
        "metadata": best_meta,
        "candidates": candidates,
        "artwork": art_bundle,
        "error": igdb_err,
    }


def _url_exists(url, timeout=2.5):
    if not url:
        return False
    try:
        r = requests.head(url, timeout=timeout, allow_redirects=True)
        return r.status_code == 200
    except Exception:
        return False

def _clean_wiki_path(raw_val):
    s = (raw_val or "").strip()
    if not s:
        return ""
    repls = {
        "game": "<Game Folder>",
        "steam": "<Steam>",
        "uid": "<UserID>",
        "userprofile": "%USERPROFILE%",
        "appdata": "%APPDATA%",
        "localappdata": "%LOCALAPPDATA%",
        "programdata": "%PROGRAMDATA%",
        "documents": r"%USERPROFILE%\Documents",
        "savedgames": r"%USERPROFILE%\Saved Games",
        "public": r"C:\Users\Public",
        "hkcu": "HKCU",
        "hklm": "HKLM",
    }
    def _sub_p(m):
        key = m.group(1).strip().lower()
        return repls.get(key, f"<{m.group(1).strip()}>")
    s = re.sub(r"\{\{[pP]\|([^}|]+)(?:\|[^}]*)?\}\}", _sub_p, s)
    s = re.sub(r"\{\{(?:file|folder|path)\|([^}|]+)(?:\|[^}]*)?\}\}", r"\1", s, flags=re.IGNORECASE)
    s = re.sub(r"\{\{[^}]+\}\}", "", s)
    s = re.sub(r"\[\[[^|\]]*\|([^\]]+)\]\]", r"\1", s)
    s = re.sub(r"\[\[([^\]]+)\]\]", r"\1", s)
    s = re.sub(r"<[^>]+>", "", s)
    return html.unescape(s).strip(" \t\r\n,|")

def _fetch_pcgw_info(titles):
    saves, configs, direct3d, wiki_url = ([], [], "", "")
    seen = []
    for t in titles:
        t = (t or "").strip()
        if t and t.lower() not in [x.lower() for x in seen]:
            seen.append(t)
    if not seen:
        return saves, configs, direct3d, wiki_url

    headers = {"User-Agent": "ChronoPlay/2.5"}
    for title in seen:
        try:
            r = requests.get(
                "https://www.pcgamingwiki.com/w/api.php",
                params={
                    "action": "query",
                    "titles": title,
                    "redirects": 1,
                    "prop": "revisions",
                    "rvprop": "content",
                    "rvslots": "main",
                    "format": "json",
                },
                headers=headers,
                timeout=4,
            )
            if r.status_code != 200:
                continue
            pages = (r.json().get("query") or {}).get("pages") or {}
            page = next(iter(pages.values()), {})
            if "revisions" not in page:
                continue
            page_title = page.get("title") or title
            wiki_url = "https://www.pcgamingwiki.com/wiki/" + requests.utils.quote(page_title.replace(" ", "_"))
            txt = page["revisions"][0]["slots"]["main"]["*"]
            for line in txt.splitlines():
                low = line.lower()
                if "{{game data/saves" in low:
                    parts = [p.strip() for p in line.strip().strip("{}").split("|")]
                    if len(parts) >= 3:
                        plat = parts[1]
                        path_str = _clean_wiki_path("|".join(parts[2:]))
                        if path_str and plat.lower() in ("windows", "steam", "epic", "gog", "microsoft store", "ubisoft connect", "ea app", "registry"):
                            entry = f"[{plat}] {path_str}"
                            if entry not in saves:
                                saves.append(entry)
                elif "{{game data/config" in low:
                    parts = [p.strip() for p in line.strip().strip("{}").split("|")]
                    if len(parts) >= 3:
                        plat = parts[1]
                        path_str = _clean_wiki_path("|".join(parts[2:]))
                        if path_str and plat.lower() in ("windows", "steam", "epic", "gog", "microsoft store", "registry"):
                            entry = f"[{plat}] {path_str}"
                            if entry not in configs:
                                configs.append(entry)
                elif "|direct3d versions" in low and "=" in line:
                    val = _clean_wiki_path(line.split("=", 1)[1])
                    if val:
                        direct3d = val
            if wiki_url:
                break
        except Exception:
            continue
    return saves[:4], configs[:4], direct3d, wiki_url

def fetch_online_game_info(game_name, include_notes=True, force_online=False):
    info = {
        "logoUrl": "",
        "bannerUrl": "",
        "iconUrl": "",
        "genre": "",
        "notes": "",
        "canonicalTitle": game_name,
    }
    if not force_online and (load_data().get("settings") or {}).get("offlineMode"):
        return info
    try:
        url = f"https://store.steampowered.com/api/storesearch/?term={requests.utils.quote(game_name)}&l=english&cc=US"
        resp = requests.get(url, timeout=4).json()
        d = {}
        appid = None
        if resp.get("total", 0) > 0:
            item = resp["items"][0]
            info["canonicalTitle"] = item.get("name") or game_name
            info["logoUrl"] = item.get("tiny_image", "").replace("capsule_sm_120", "header")
            appid = item.get("id")
            if appid:
                try:
                    det = requests.get(
                        f"https://store.steampowered.com/api/appdetails?appids={appid}&l=english",
                        timeout=3.5,
                    ).json()
                    app_entry = det.get(str(appid), {})
                    if app_entry.get("success") and isinstance(app_entry.get("data"), dict):
                        d = app_entry["data"]
                        if d.get("header_image"):
                            info["logoUrl"] = d["header_image"]
                        genres = [x.get("description", "") for x in d.get("genres", []) if x.get("description")]
                        if genres:
                            info["genre"] = ", ".join(genres[:2])
                except Exception:
                    pass

                # Prefer crisp un-cropped Steam library artwork assets
                cdn = f"https://shared.fastly.steamstatic.com/store_item_assets/steam/apps/{appid}"
                cap_616 = f"{cdn}/capsule_616x353.jpg"
                hero_img = f"{cdn}/library_hero.jpg"
                poster_2x = f"{cdn}/library_600x900_2x.jpg"
                poster_1x = f"{cdn}/library_600x900.jpg"

                if _url_exists(cap_616):
                    info["logoUrl"] = cap_616

                if _url_exists(hero_img):
                    info["bannerUrl"] = hero_img
                elif d.get("screenshots") and isinstance(d["screenshots"], list) and d["screenshots"][0].get("path_full"):
                    info["bannerUrl"] = d["screenshots"][0]["path_full"]
                elif d.get("background_raw"):
                    info["bannerUrl"] = d["background_raw"]
                elif d.get("background"):
                    info["bannerUrl"] = d["background"]

                if _url_exists(poster_2x):
                    info["iconUrl"] = poster_2x
                elif _url_exists(poster_1x):
                    info["iconUrl"] = poster_1x

        if include_notes:
            note_lines = []
            short_desc = html.unescape(re.sub(r"<[^>]+>", " ", d.get("short_description") or "")).strip()
            short_desc = re.sub(r"\s+", " ", short_desc)
            if short_desc:
                note_lines.append(f"Overview: {short_desc}")

            meta_bits = []
            devs = [x for x in (d.get("developers") or []) if x]
            pubs = [x for x in (d.get("publishers") or []) if x]
            rel = ((d.get("release_date") or {}).get("date") or "").strip()
            ctrl = (d.get("controller_support") or "").strip()
            if devs:
                meta_bits.append(f"Developer: {', '.join(devs[:2])}")
            if pubs and pubs != devs:
                meta_bits.append(f"Publisher: {', '.join(pubs[:2])}")
            if rel:
                meta_bits.append(f"Released: {rel}")
            if ctrl:
                meta_bits.append(f"Controller: {ctrl.title()}")

            saves, configs, d3d, wiki_url = _fetch_pcgw_info([info["canonicalTitle"], game_name])
            if d3d:
                meta_bits.append(f"DirectX: {d3d}")
            if meta_bits:
                note_lines.append(" | ".join(meta_bits))

            if configs:
                note_lines.append("")
                note_lines.append("Config File(s):")
                for c in configs:
                    note_lines.append(f"- {c}")
            if saves:
                note_lines.append("")
                note_lines.append("Save Location(s):")
                for sv in saves:
                    note_lines.append(f"- {sv}")
            if wiki_url:
                note_lines.append("")
                note_lines.append(f"PCGamingWiki: {wiki_url}")

            info["notes"] = "\n".join(note_lines).strip()
    except Exception:
        pass
    return info

def fetch_game_metadata(game_name):
    info = fetch_online_game_info(game_name, include_notes=False)
    return info.get("logoUrl", ""), info.get("genre", "")

def _norm_title(title):
    return re.sub(r"[^a-z0-9]", "", (title or "").lower())

def _norm_path(p):
    if not p or "://" in p:
        return (p or "").strip().lower()
    try:
        return os.path.normcase(os.path.abspath(p.strip()))
    except Exception:
        return p.strip().lower()

def _prefetch_online_metadata(
    settings,
    game_name,
    exe_path="",
    exe_name="",
    has_logo=False,
    has_banner=False,
    has_icon=False,
    has_genre=False,
    has_notes=False,
):
    """Fetch IGDB/SGDB or legacy Steam/PCGW metadata outside state_lock."""
    fetched = {"logoUrl": "", "bannerUrl": "", "iconUrl": "", "genre": "", "notes": ""}
    ident = None
    if (settings or {}).get("autoFetchMeta", True) and not (settings or {}).get("offlineMode"):
        ident = identify_and_fetch_game(raw_title=game_name, exe_path=exe_path, exe_name=exe_name, fetch_art=True)
        if ident.get("status") == "unconfigured" and (not has_logo or not has_banner or not has_icon or not has_genre or not has_notes):
            fetched = fetch_online_game_info(game_name, include_notes=True)
    return ident, fetched


def get_or_create_game(
    data,
    game_name,
    exe_name="",
    launch_path="",
    collections=None,
    launch_args=None,
    genre=None,
    logo_url=None,
    icon_url=None,
    banner_url=None,
    notes=None,
    game_id=None,
    custom_art=None,
    prefetched=None,
    defer_online=False,
):
    target = None
    if game_id:
        target = next((g for g in data["games"] if g["id"] == game_id), None)
    if not target:
        norm_lp = _norm_path(launch_path)
        norm_t = _norm_title(game_name)
        for g in data["games"]:
            g_lp = _norm_path(g.get("launchPath", ""))
            if norm_lp and g_lp and norm_lp == g_lp:
                target = g
                break
            if norm_t and _norm_title(g.get("title", "")) == norm_t:
                target = g
                break
            if exe_name and g.get("exeName", "").lower() == exe_name.lower() and not (norm_lp and g_lp and norm_lp != g_lp):
                target = g
                break

    if target is not None:
        changed = False
        ca = target.setdefault("customArt", {"logo": False, "banner": False, "icon": False})
        if isinstance(custom_art, dict):
            for k in ("logo", "banner", "icon"):
                if k in custom_art and ca.get(k) != bool(custom_art[k]):
                    ca[k] = bool(custom_art[k])
                    changed = True
        if game_id and game_name and target.get("title") != game_name:
            target["title"] = game_name
            changed = True
        if logo_url is not None:
            if target.get("logoUrl") != logo_url:
                target["logoUrl"] = logo_url
                changed = True
        if icon_url is not None and target.get("iconUrl") != icon_url:
            target["iconUrl"] = icon_url
            changed = True
        if banner_url is not None and target.get("bannerUrl") != banner_url:
            target["bannerUrl"] = banner_url
            changed = True
        if notes is not None and target.get("notes") != notes:
            target["notes"] = notes
            changed = True
        if exe_name and (game_id or not target.get("exeName")):
            if target.get("exeName") != exe_name:
                target["exeName"] = exe_name
                changed = True
        if launch_path is not None and (game_id or (launch_path and target.get("launchPath") != launch_path)):
            if target.get("launchPath") != launch_path:
                target["launchPath"] = launch_path
                changed = True
        if launch_args is not None and target.get("launchArgs") != launch_args:
            target["launchArgs"] = launch_args
            changed = True
        if genre is not None and target.get("genre") != genre:
            target["genre"] = genre
            changed = True
        if collections is not None:
            target["collections"] = collections
            changed = True
        if changed:
            save_data(data)
        return target

    settings = data.get("settings") or {}
    if prefetched is not None:
        ident, fetched = prefetched
    elif defer_online:
        ident, fetched = None, {"logoUrl": "", "bannerUrl": "", "iconUrl": "", "genre": "", "notes": ""}
    else:
        ident, fetched = _prefetch_online_metadata(
            settings,
            game_name,
            exe_path=launch_path,
            exe_name=exe_name,
            has_logo=bool(logo_url),
            has_banner=bool(banner_url),
            has_icon=bool(icon_url),
            has_genre=(genre is not None),
            has_notes=(notes is not None),
        )
    init_notes = notes if notes is not None else fetched["notes"]
    new_game = {
        "id": f"game_{uuid.uuid4().hex[:8]}",
        "title": game_name,
        "exeName": exe_name,
        "launchPath": launch_path or "",
        "launchArgs": launch_args or "",
        "genre": genre if genre else fetched["genre"],
        "collections": collections or [],
        "configPaths": [],
        "lastBackup": "",
        "backupHistory": [],
        "modLinks": [],
        "lastPlayed": "",
        "addedAt": datetime.now().strftime("%Y-%m-%d"),
        "logoUrl": logo_url if logo_url else fetched["logoUrl"],
        "bannerUrl": banner_url if banner_url else fetched["bannerUrl"],
        "iconUrl": icon_url if icon_url else fetched["iconUrl"],
        "notes": init_notes,
        "noteTabs": {"general": init_notes, "builds": "", "tips": "", "story": ""},
        "achievements": [],
        "totalSeconds": 0,
        "tags": [],
        "status": "",
        "excludeUpdates": False,
        "updateInfo": {},
        "installDir": "",
        "storageBytes": None,
        "perfStats": {},
        "metadata": {},
        "metadataStatus": "",
        "customArt": {
            "logo": bool((custom_art and custom_art.get("logo")) or logo_url),
            "banner": bool((custom_art and custom_art.get("banner")) or banner_url),
            "icon": bool((custom_art and custom_art.get("icon")) or icon_url),
        },
    }
    if ident:
        if ident.get("confident") and ident.get("metadata"):
            _apply_igdb_metadata_to_game(new_game, ident["metadata"], artwork=ident.get("artwork"), force_art=False)
            new_game["metadataStatus"] = "matched"
        elif ident.get("status") == "needs_selection":
            new_game["metadataStatus"] = "needs_selection"
            # Do not assign uncertain metadata; apply SGDB art only if confidently resolved by Steam/title
            if ident.get("artwork"):
                buckets = (ident["artwork"] or {}).get("artwork") or {}
                ca = new_game["customArt"]
                if not new_game["logoUrl"] and not ca["logo"] and (buckets.get("grid") or buckets.get("vertical_cover")):
                    u = (buckets.get("grid") or buckets.get("vertical_cover"))[0].get("url", "")
                    if u:
                        new_game["logoUrl"] = _download_cached_asset(u, prefix="grid")
                if not new_game["bannerUrl"] and not ca["banner"] and buckets.get("hero"):
                    u = buckets["hero"][0].get("url", "")
                    if u:
                        new_game["bannerUrl"] = _download_cached_asset(u, prefix="hero")
        elif ident.get("status") == "not_found":
            new_game["metadataStatus"] = "not_found"
    data["games"].append(new_game)
    log_history_event(data, "game_added", new_game["id"], new_game["title"], f"Added via {exe_name or 'manual entry'}")
    if launch_path and ("://" in launch_path or os.path.exists(launch_path)):
        log_history_event(data, "install_detected", new_game["id"], new_game["title"], launch_path)
    push_notification(data, "library", "Game Added", f"Added {new_game['title']} to your library.", game_id=new_game["id"], dedup_key=f"added_{new_game['id']}")
    save_data(data)
    return new_game

# ==========================================
# 3. AUTOMATIC GAME FOLDER SCANNER
# ==========================================
def find_steam_library_folders(extra_folders=None):
    roots = []
    candidate_bases = [
        r"C:\Program Files (x86)\Steam",
        r"C:\Program Files\Steam",
        r"D:\Steam",
        r"D:\SteamLibrary",
        r"E:\Steam",
        r"E:\SteamLibrary",
        r"F:\Steam",
        r"F:\SteamLibrary",
    ]
    vdf_path = r"C:\Program Files (x86)\Steam\steamapps\libraryfolders.vdf"
    if os.path.exists(vdf_path):
        try:
            with open(vdf_path, "r", encoding="utf-8", errors="ignore") as f:
                txt = f.read()
                for m in re.findall(r'"path"\s+"([^"]+)"', txt):
                    clean = m.replace("\\\\", "\\")
                    if clean not in candidate_bases:
                        candidate_bases.append(clean)
        except Exception:
            pass

    for base in candidate_bases:
        common = os.path.join(base, "steamapps", "common")
        if os.path.isdir(common) and common not in roots:
            roots.append(common)

    default_extras = [
        r"C:\Games", r"D:\Games", r"E:\Games", r"F:\Games",
        r"C:\XboxGames", r"D:\XboxGames", r"E:\XboxGames", r"F:\XboxGames",
        r"C:\Program Files\Epic Games", r"D:\Epic Games", r"E:\Epic Games", r"F:\Epic Games",
        r"C:\GOG Games", r"D:\GOG Games", r"E:\GOG Games", r"F:\GOG Games",
        r"C:\Program Files (x86)\Ubisoft\Ubisoft Game Launcher\games",
        r"D:\Ubisoft\Ubisoft Game Launcher\games",
    ]
    for extra in default_extras + list(extra_folders or []):
        if extra and os.path.isdir(extra) and extra not in roots:
            roots.append(extra)
    return roots

def scan_pc_for_games(data=None):
    if data is not None:
        scan_folders = list(data.get("scanFolders", []))
        existing_paths = {_norm_path(g.get("launchPath", "")) for g in data["games"] if g.get("launchPath")}
        existing_titles = {g.get("title", "").lower() for g in data["games"]}
        settings = copy.deepcopy(data.get("settings") or {})
    else:
        with state_lock:
            snap = load_data()
            scan_folders = list(snap.get("scanFolders", []))
            existing_paths = {_norm_path(g.get("launchPath", "")) for g in snap["games"] if g.get("launchPath")}
            existing_titles = {g.get("title", "").lower() for g in snap["games"]}
            settings = copy.deepcopy(snap.get("settings") or {})

    roots = find_steam_library_folders(scan_folders)
    discovered = []
    manual_needed = []
    seen_paths = set(existing_paths)
    seen_titles = set(existing_titles)

    # Check Epic Games launcher manifests if available (outside state_lock)
    epic_manifests = r"C:\ProgramData\Epic\EpicGamesLauncher\Data\Manifests"
    if os.path.isdir(epic_manifests):
        try:
            for fn in os.listdir(epic_manifests):
                if not fn.lower().endswith(".item"):
                    continue
                try:
                    with open(os.path.join(epic_manifests, fn), "r", encoding="utf-8", errors="ignore") as mf:
                        mdata = json.load(mf)
                    title = (mdata.get("DisplayName") or "").strip()
                    inst = (mdata.get("InstallLocation") or "").strip()
                    rel_exe = (mdata.get("LaunchExecutable") or "").strip()
                    if title and inst and rel_exe:
                        full_p = os.path.join(inst, rel_exe)
                        low = os.path.basename(full_p).lower()
                        norm_p = _norm_path(full_p)
                        if os.path.isfile(full_p) and low.endswith(".exe") and norm_p not in seen_paths and title.lower() not in seen_titles:
                            seen_paths.add(norm_p)
                            seen_titles.add(title.lower())
                            pref = _prefetch_online_metadata(settings, title, exe_path=full_p, exe_name=low)
                            discovered.append((title, low, full_p, pref))
                except Exception:
                    continue
        except Exception:
            pass

    for root in roots:
        try:
            entries = os.listdir(root)
        except Exception:
            continue

        for folder in entries:
            if folder.lower() in ("steamworks shared", "steam controller configs", "redist", "directx"):
                continue
            folder_path = os.path.join(root, folder)
            if not os.path.isdir(folder_path):
                continue
            if folder.lower() in seen_titles:
                continue

            # Collect candidate .exe files up to 2 levels deep
            candidates = []
            for dirpath, dirnames, filenames in os.walk(folder_path):
                depth = dirpath[len(folder_path):].count(os.sep)
                if depth > 2:
                    dirnames[:] = []
                    continue
                for fn in filenames:
                    if not fn.lower().endswith(".exe"):
                        continue
                    low = fn.lower()
                    if any(bad in low for bad in IGNORE_EXE_KEYWORDS):
                        continue
                    full_p = os.path.join(dirpath, fn)
                    try:
                        size_mb = os.path.getsize(full_p) / (1024 * 1024)
                    except Exception:
                        size_mb = 0
                    if size_mb >= 2.0:  # Ignore tiny helper binaries
                        candidates.append((full_p, low, size_mb))

            if not candidates:
                manual_needed.append({"folderName": folder, "folderPath": folder_path, "candidates": []})
                continue

            clean_folder = re.sub(r"[^a-z0-9]", "", folder.lower())
            best = None
            for full_p, low, size_mb in candidates:
                clean_exe = re.sub(r"[^a-z0-9]", "", low[:-4])
                if clean_exe == clean_folder or (len(clean_folder) >= 4 and clean_folder in clean_exe):
                    best = (full_p, low)
                    break

            if not best and len(candidates) == 1:
                best = (candidates[0][0], candidates[0][1])

            if best:
                full_p, low = best
                norm_p = _norm_path(full_p)
                if norm_p not in seen_paths:
                    seen_paths.add(norm_p)
                    seen_titles.add(folder.lower())
                    pref = _prefetch_online_metadata(settings, folder, exe_path=full_p, exe_name=low)
                    discovered.append((folder, low, full_p, pref))
            else:
                candidates.sort(key=lambda x: x[2], reverse=True)
                manual_needed.append({
                    "folderName": folder,
                    "folderPath": folder_path,
                    "candidates": [{"path": c[0], "exe": c[1], "sizeMb": round(c[2], 1)} for c in candidates[:6]],
                })

    added = []
    needs_match = []
    def _merge_scan(target_data):
        cur_paths = {_norm_path(g.get("launchPath", "")) for g in target_data["games"] if g.get("launchPath")}
        cur_titles = {g.get("title", "").lower() for g in target_data["games"]}
        for title, low, full_p, pref in discovered:
            np = _norm_path(full_p)
            if np in cur_paths or title.lower() in cur_titles:
                continue
            GAME_EXECUTABLES[low] = {"title": title, "launchPath": full_p}
            g_obj = get_or_create_game(target_data, title, low, full_p, prefetched=pref)
            cur_paths.add(np)
            cur_titles.add(title.lower())
            added.append({"title": title, "exe": low, "path": full_p, "gameId": g_obj["id"], "metadataStatus": g_obj.get("metadataStatus", "")})
            if g_obj.get("metadataStatus") in ("needs_selection", "not_found"):
                needs_match.append({"gameId": g_obj["id"], "title": g_obj["title"], "exe": low})
        save_executables(GAME_EXECUTABLES)
        save_data(target_data)

    if data is not None:
        _merge_scan(data)
    else:
        with state_lock:
            _merge_scan(load_data())

    return {"added": added, "manual": manual_needed, "needsMatch": needs_match, "scannedRoots": roots}

# ==========================================
# 4. SETTINGS SYNC (CONFIG / KEYBIND VAULT)
# ==========================================
def _dir_size(path):
    total = 0
    if os.path.isfile(path):
        return os.path.getsize(path)
    for root_d, _, files in os.walk(path):
        for fn in files:
            try:
                total += os.path.getsize(os.path.join(root_d, fn))
            except Exception:
                pass
    return total

def backup_game_configs(game, label=""):
    paths = game.get("configPaths") or []
    if not paths:
        return False, "No save or config files/folders linked for this game."

    game_vault = os.path.join(VAULT_DIR, game["id"])
    backups_root = os.path.join(game_vault, "backups")
    bid = f"b_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:4]}"
    snap_dir = os.path.join(backups_root, bid)
    os.makedirs(snap_dir, exist_ok=True)

    manifest = []
    copied = 0
    total_bytes = 0
    for idx, src in enumerate(paths):
        if not os.path.exists(src):
            continue
        base_name = os.path.basename(src.rstrip("\\/")) or f"item_{idx}"
        dst = os.path.join(snap_dir, f"{idx}_{base_name}")
        try:
            if os.path.isdir(src):
                shutil.copytree(src, dst, dirs_exist_ok=True)
            else:
                shutil.copy2(src, dst)
            total_bytes += _dir_size(dst)
            manifest.append({"index": idx, "name": base_name, "originalPath": src, "isDir": os.path.isdir(src)})
            copied += 1
        except Exception:
            continue

    if copied == 0:
        shutil.rmtree(snap_dir, ignore_errors=True)
        return False, "Could not copy any linked files (verify paths exist)."

    with open(os.path.join(snap_dir, "_manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)

    stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    game["lastBackup"] = stamp[:16]
    hist = game.setdefault("backupHistory", [])
    hist.insert(0, {
        "id": bid,
        "timestamp": stamp,
        "label": (label or "").strip() or f"Snapshot #{len(hist) + 1}",
        "fileCount": copied,
        "sizeBytes": total_bytes,
    })
    # Retain up to 12 backups per game to keep vault tidy
    while len(hist) > 12:
        old = hist.pop()
        old_dir = os.path.join(backups_root, old.get("id", ""))
        if os.path.isdir(old_dir):
            shutil.rmtree(old_dir, ignore_errors=True)

    return True, f"Saved backup '{hist[0]['label']}' ({copied} item(s)) at {stamp[:16]}"

def restore_game_configs(game, backup_id=""):
    game_vault = os.path.join(VAULT_DIR, game["id"])
    backups_root = os.path.join(game_vault, "backups")
    target_dir = ""
    if backup_id:
        cand = os.path.join(backups_root, os.path.basename(backup_id))
        if os.path.isfile(os.path.join(cand, "_manifest.json")):
            target_dir = cand
    elif game.get("backupHistory"):
        latest_id = game["backupHistory"][0].get("id", "")
        cand = os.path.join(backups_root, os.path.basename(latest_id))
        if os.path.isfile(os.path.join(cand, "_manifest.json")):
            target_dir = cand

    if not target_dir and os.path.isfile(os.path.join(game_vault, "_manifest.json")):
        target_dir = game_vault

    if not target_dir:
        return False, "No backup snapshot found in Save & Config Vault."

    with open(os.path.join(target_dir, "_manifest.json"), "r", encoding="utf-8") as f:
        manifest = json.load(f)

    restored = 0
    for item in manifest:
        src = os.path.join(target_dir, f"{item['index']}_{item['name']}")
        dst = item["originalPath"]
        if not os.path.exists(src):
            continue
        try:
            if item["isDir"]:
                shutil.copytree(src, dst, dirs_exist_ok=True)
            else:
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy2(src, dst)
            restored += 1
        except Exception:
            continue

    if restored == 0:
        return False, "Failed to restore files (check folder permissions)."
    return True, f"Restored {restored} item(s) to original locations!"

def delete_game_backup(game, backup_id):
    hist = game.get("backupHistory") or []
    bid = os.path.basename((backup_id or "").strip())
    new_hist = [h for h in hist if h.get("id") != bid]
    if len(new_hist) == len(hist):
        return False, "Backup entry not found."
    game["backupHistory"] = new_hist
    bdir = os.path.join(VAULT_DIR, game["id"], "backups", bid)
    if os.path.isdir(bdir):
        shutil.rmtree(bdir, ignore_errors=True)
    game["lastBackup"] = new_hist[0]["timestamp"][:16] if new_hist else ""
    return True, "Deleted backup snapshot."

# ==========================================
# 5. WINDOWS PROCESS DETECTION & LAUNCHER
# ==========================================
def get_foreground_exe():
    try:
        hwnd = win32gui.GetForegroundWindow()
        _, pid = win32process.GetWindowThreadProcessId(hwnd)
        if pid > 0:
            return psutil.Process(pid).name().lower()
    except Exception:
        pass
    return None

def find_running_game(data=None, cached_pid=None, cached_exe=None):
    # Ultra-fast path: if we already know the active game PID, check only that PID
    if cached_pid and cached_exe:
        try:
            p = psutil.Process(cached_pid)
            if p.is_running() and (p.name() or "").lower() == cached_exe:
                matched_id = None
                matched_title = None
                matched_lp = ""
                if data:
                    for g in data.get("games", []):
                        if (g.get("exeName") or "").lower() == cached_exe:
                            matched_id = g["id"]
                            matched_title = g["title"]
                            matched_lp = g.get("launchPath", "")
                            break
                if matched_title:
                    return cached_exe, matched_title, matched_lp, matched_id, cached_pid
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass

    path_lookup = {}
    known_exes = set(GAME_EXECUTABLES.keys())
    if data:
        for g in data.get("games", []):
            ex = (g.get("exeName") or "").strip().lower()
            if ex:
                known_exes.add(ex)
            lp = g.get("launchPath", "")
            if lp and "://" not in lp:
                path_lookup[_norm_path(lp)] = g

    if not known_exes:
        return None, None, "", None, None

    fallback = None
    # Iterate only pid + name first (no OpenProcess on unrelated processes)
    for proc in psutil.process_iter(["pid", "name"]):
        try:
            exe = (proc.info["name"] or "").lower()
            if exe not in known_exes:
                continue
            pid = proc.info["pid"]
            try:
                full_path = proc.exe() or ""
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                full_path = ""
            if full_path and _norm_path(full_path) in path_lookup:
                g = path_lookup[_norm_path(full_path)]
                return exe, g["title"], g["launchPath"], g["id"], pid
            if fallback is None and exe in GAME_EXECUTABLES:
                entry = GAME_EXECUTABLES[exe]
                if full_path and os.path.exists(full_path) and not entry.get("launchPath"):
                    entry["launchPath"] = full_path
                    save_executables(GAME_EXECUTABLES)
                fallback = (exe, entry["title"], entry.get("launchPath", full_path), None, pid)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return fallback if fallback else (None, None, "", None, None)

def parse_launch_args(args_str):
    if not args_str or not args_str.strip():
        return []
    try:
        tokens = shlex.split(args_str, posix=False)
        cleaned = []
        for t in tokens:
            if len(t) >= 2 and ((t[0] == '"' and t[-1] == '"') or (t[0] == "'" and t[-1] == "'")):
                cleaned.append(t[1:-1])
            else:
                cleaned.append(t)
        return cleaned
    except Exception:
        return args_str.split()

_ALLOWED_LAUNCH_URI_SCHEMES = {
    "steam", "com.epicgames.launcher", "uplay", "upc", "goggalaxy",
    "battlenet", "origin", "origin2", "ea", "xbox", "ms-gamebar",
    "riotclient", "itch", "rockstar",
}


def launch_game_target(target_path, launch_args=""):
    if not target_path:
        return False, "No executable path or launch URI configured."
    try:
        if "://" in target_path or (":" in target_path and not re.match(r"^[a-zA-Z]:[\\/]", target_path)):
            scheme = urllib.parse.urlparse(target_path).scheme.lower()
            if scheme not in _ALLOWED_LAUNCH_URI_SCHEMES and not scheme.startswith("ms-xbl-"):
                return False, f"Blocked unsupported launch URI scheme: {scheme or 'unknown'}"
            os.startfile(target_path)
            return True, "Launched via URI"
        if not os.path.exists(target_path):
            return False, f"File not found: {target_path}"
        work_dir = os.path.dirname(target_path)
        extra_args = parse_launch_args(launch_args)
        subprocess.Popen([target_path, *extra_args], cwd=work_dir, close_fds=True)
        return True, "Launched"
    except Exception as e:
        return False, str(e)

def _cached_path_exists(lp):
    if not lp or "://" in lp:
        return True
    now = time.time()
    cached = _exe_exists_cache.get(lp)
    if cached and (now - cached[1]) < 15.0:
        return cached[0]
    ok = os.path.exists(lp)
    _exe_exists_cache[lp] = (ok, now)
    return ok

# ---------------------------------------------------------------------------
# Update Tracking, Storage Scanner & Optional Performance Integration (RTSS)
# ---------------------------------------------------------------------------

def _find_steamapps_dirs():
    dirs = []
    candidate_bases = [
        r"C:\Program Files (x86)\Steam",
        r"C:\Program Files\Steam",
        r"D:\Steam",
        r"D:\SteamLibrary",
        r"E:\Steam",
        r"E:\SteamLibrary",
        r"F:\Steam",
        r"F:\SteamLibrary",
    ]
    vdf_path = r"C:\Program Files (x86)\Steam\steamapps\libraryfolders.vdf"
    if os.path.exists(vdf_path):
        try:
            with open(vdf_path, "r", encoding="utf-8", errors="ignore") as f:
                for m in re.findall(r'"path"\s+"([^"]+)"', f.read()):
                    clean = m.replace("\\\\", "\\")
                    if clean not in candidate_bases:
                        candidate_bases.append(clean)
        except Exception:
            pass
    for base in candidate_bases:
        sa = os.path.join(base, "steamapps")
        if os.path.isdir(sa) and sa not in dirs:
            dirs.append(sa)
    return dirs


def _parse_steam_acf_manifests():
    """Read Steam appmanifest_*.acf metadata keyed by str(appid) and normalized install dir."""
    by_appid = {}
    by_dir = {}
    for sa in _find_steamapps_dirs():
        try:
            for fn in os.listdir(sa):
                if not (fn.startswith("appmanifest_") and fn.endswith(".acf")):
                    continue
                fpath = os.path.join(sa, fn)
                try:
                    with open(fpath, "r", encoding="utf-8", errors="ignore") as f:
                        txt = f.read()
                    fields = {}
                    for k, v in re.findall(r'"([^"]+)"\s+"([^"]*)"', txt):
                        if k not in fields:
                            fields[k.lower()] = v
                    appid = fields.get("appid") or ""
                    inst_rel = fields.get("installdir") or ""
                    full_inst = os.path.join(sa, "common", inst_rel) if inst_rel else ""
                    info = {
                        "appid": appid,
                        "name": fields.get("name", ""),
                        "installDir": full_inst,
                        "sizeOnDisk": int(fields.get("sizeondisk") or 0),
                        "buildId": fields.get("buildid", ""),
                        "lastUpdated": int(fields.get("lastupdated") or 0),
                        "stateFlags": int(fields.get("stateflags") or 0),
                    }
                    if appid:
                        by_appid[str(appid)] = info
                    if full_inst:
                        by_dir[_norm_path(full_inst)] = info
                except Exception:
                    continue
        except Exception:
            continue
    return by_appid, by_dir


def _get_exe_file_version(exe_path):
    """Read genuine Windows PE FileVersion resource when available."""
    if not exe_path or "://" in exe_path or not os.path.isfile(exe_path):
        return ""
    try:
        info = win32api.GetFileVersionInfo(exe_path, "\\")
        ms = info.get("FileVersionMS", 0)
        ls = info.get("FileVersionLS", 0)
        ver = f"{win32api.HIWORD(ms)}.{win32api.LOWORD(ms)}.{win32api.HIWORD(ls)}.{win32api.LOWORD(ls)}"
        return "" if ver == "0.0.0.0" else ver
    except Exception:
        return ""


def check_game_updates(data=None, game_id=None, force=False):
    """Check reliable Steam manifest / Steam News & PE versions without holding state_lock during I/O."""
    if data is not None:
        offline = bool((data.get("settings") or {}).get("offlineMode"))
        candidates = copy.deepcopy(data.get("games", []))
    else:
        with state_lock:
            snap = load_data()
            offline = bool((snap.get("settings") or {}).get("offlineMode"))
            candidates = copy.deepcopy(snap.get("games", []))

    by_appid, by_dir = _parse_steam_acf_manifests()
    now_ts = time.time()
    checked = 0
    updates_found = 0
    results = []

    for g in candidates:
        if game_id and g.get("id") != game_id:
            continue
        if g.get("excludeUpdates"):
            continue
        prev = g.get("updateInfo") if isinstance(g.get("updateInfo"), dict) else {}
        if not force and prev.get("checkedTs") and (now_ts - float(prev["checkedTs"])) < 3600:
            continue

        checked += 1
        lp = (g.get("launchPath") or "").strip()
        appid = _extract_steam_appid(g)
        acf = by_appid.get(str(appid)) if appid else None
        if not acf and lp and "://" not in lp:
            norm_lp = _norm_path(lp)
            for d_norm, m in by_dir.items():
                if d_norm and norm_lp.startswith(d_norm + os.sep) or norm_lp == d_norm:
                    acf = m
                    appid = m.get("appid") or appid
                    break

        pe_ver = _get_exe_file_version(lp)
        installed_ver = ""
        source = ""
        status = "unverified"
        update_avail = False
        latest_ver = ""
        latest_date = ""
        changelog_url = ""

        if acf:
            source = "Steam"
            installed_ver = f"Build {acf['buildId']}" if acf.get("buildId") else pe_ver
            if acf.get("lastUpdated"):
                latest_date = datetime.fromtimestamp(acf["lastUpdated"], timezone.utc).strftime("%Y-%m-%d")
            if (acf.get("stateFlags", 0) & 2) != 0:
                update_avail = True
                status = "update_available"
                latest_ver = "Pending in Steam"
            else:
                status = "up_to_date"
            changelog_url = f"https://store.steampowered.com/news/app/{appid}" if appid else ""

        if appid and not offline:
            try:
                r = requests.get(
                    f"https://api.steampowered.com/ISteamNews/GetNewsForApp/v2/?appid={appid}&count=4&feeds=steam_community_announcements",
                    timeout=5,
                )
                if r.status_code == 200:
                    news = ((r.json().get("appnews") or {}).get("newsitems") or [])
                    if news:
                        top_n = news[0]
                        n_ts = int(top_n.get("date") or 0)
                        n_title = (top_n.get("title") or "").strip()
                        n_url = (top_n.get("url") or "").strip()
                        if n_ts:
                            n_date = datetime.fromtimestamp(n_ts, timezone.utc).strftime("%Y-%m-%d")
                            latest_date = n_date
                            m_ver = re.search(r"\b(v?\d+\.\d+(?:\.\d+)*)\b", n_title, re.IGNORECASE)
                            latest_ver = m_ver.group(1) if m_ver else n_title[:48]
                            if n_url:
                                changelog_url = n_url
                            source = "Steam News" if not acf else "Steam"
                            if acf and acf.get("lastUpdated") and n_ts > (acf["lastUpdated"] + 86400):
                                if re.search(r"\b(patch|update|hotfix|version|notes|release)\b", n_title, re.IGNORECASE):
                                    update_avail = True
                                    status = "update_available"
                            elif not acf:
                                status = "news_only"
            except Exception:
                pass
        elif not acf:
            installed_ver = pe_ver
            status = "unverified"
            source = "Local .EXE" if pe_ver else ""

        if update_avail:
            updates_found += 1
        results.append({
            "gameId": g["id"],
            "updateAvail": bool(update_avail),
            "dedup": f"upd_{g['id']}_{latest_date}_{latest_ver}" if update_avail else "",
            "updateInfo": {
                "installedVersion": installed_ver,
                "latestVersion": latest_ver,
                "latestDate": latest_date,
                "updateAvailable": bool(update_avail),
                "source": source,
                "status": status,
                "checkedAt": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "checkedTs": now_ts,
                "changelogUrl": changelog_url,
                "notifiedKey": prev.get("notifiedKey", ""),
            },
        })

    def _apply_updates(target_data):
        by_id = {x["id"]: x for x in target_data.get("games", [])}
        for res in results:
            tg = by_id.get(res["gameId"])
            if not tg:
                continue
            info = dict(res["updateInfo"])
            if res["updateAvail"] and res["dedup"]:
                prev_k = (tg.get("updateInfo") or {}).get("notifiedKey", "")
                if prev_k != res["dedup"]:
                    push_notification(
                        target_data,
                        "updates",
                        f"Update Available: {tg['title']}",
                        f"{info['latestVersion'] or 'New update'} ({info['latestDate'] or 'Steam'}) detected.",
                        game_id=tg["id"],
                        dedup_key=res["dedup"],
                    )
                    info["notifiedKey"] = res["dedup"]
                else:
                    info["notifiedKey"] = prev_k
            tg["updateInfo"] = info
        save_data(target_data)

    if data is not None:
        _apply_updates(data)
    elif results:
        with state_lock:
            _apply_updates(load_data())
    return {"checked": checked, "updatesFound": updates_found, "offline": offline}


_UNSAFE_SCAN_ROOTS = {
    "c:\\", "d:\\", "e:\\", "f:\\", "c:\\program files", "c:\\program files (x86)",
    "c:\\windows", "c:\\users", "c:\\programdata",
}


def _infer_game_install_dir(game, by_appid=None, by_dir=None):
    custom_dir = (game.get("installDir") or "").strip()
    if custom_dir:
        return custom_dir, "custom"
    appid = _extract_steam_appid(game)
    if by_appid and appid and appid in by_appid:
        d = by_appid[appid].get("installDir") or ""
        if d:
            return d, "steam"
    lp = (game.get("launchPath") or "").strip()
    if not lp or "://" in lp:
        return "", "uri"
    norm_lp = os.path.normpath(lp)
    parent = os.path.dirname(norm_lp)
    # Climb out of bin / win64 / binaries subfolders cleanly up to 2 levels
    cur = parent
    for _ in range(2):
        base = os.path.basename(cur).lower()
        up = os.path.dirname(cur)
        if base in _GENERIC_FOLDER_NAMES and up and os.path.normpath(up).lower() not in _UNSAFE_SCAN_ROOTS and len(up) > 3:
            cur = up
        else:
            break
    if cur.lower().rstrip("\\/") + "\\" in _UNSAFE_SCAN_ROOTS or cur.lower() in _UNSAFE_SCAN_ROOTS:
        return parent, "exe_dir"
    return cur, "inferred"


def _bounded_dir_size(path, max_files=40000):
    if not path or not os.path.isdir(path):
        return None
    total = 0
    cnt = 0
    try:
        for dp, _, fns in os.walk(path):
            for fn in fns:
                cnt += 1
                if cnt > max_files:
                    return total
                try:
                    total += os.path.getsize(os.path.join(dp, fn))
                except OSError:
                    pass
    except Exception:
        return None
    return total


def scan_library_storage(data=None):
    """Analyze installed game directories, drive distribution, missing paths, and duplicate directories without holding state_lock."""
    if data is not None:
        games = copy.deepcopy(data.get("games", []))
    else:
        with state_lock:
            games = copy.deepcopy(load_data().get("games", []))

    by_appid, by_dir = _parse_steam_acf_manifests()
    rows = []
    dir_owners = {}
    drive_totals = {}
    total_bytes = 0

    for g in games:
        inst_dir, src = _infer_game_install_dir(g, by_appid, by_dir)
        size_bytes = None
        missing = False
        drive = ""

        if inst_dir:
            norm_d = _norm_path(inst_dir)
            dir_owners.setdefault(norm_d, []).append(g["id"])
            drive = os.path.splitdrive(inst_dir)[0].upper()
            if src == "steam" and os.path.isdir(inst_dir):
                appid = _extract_steam_appid(g)
                acf = by_appid.get(str(appid))
                if acf and acf.get("sizeOnDisk", 0) > 0:
                    size_bytes = acf["sizeOnDisk"]
            if size_bytes is None:
                if os.path.isdir(inst_dir):
                    size_bytes = _bounded_dir_size(inst_dir)
                else:
                    missing = True
        elif (g.get("launchPath") or "").strip() and "://" not in g.get("launchPath", ""):
            missing = not os.path.exists(g["launchPath"])

        if size_bytes is not None:
            total_bytes += size_bytes
            if drive:
                drive_totals[drive] = drive_totals.get(drive, 0) + size_bytes

        rows.append({
            "gameId": g["id"],
            "installDir": inst_dir,
            "drive": drive,
            "sizeBytes": size_bytes,
            "missing": missing,
            "source": src,
        })

    dup_dirs = {d: ids for d, ids in dir_owners.items() if len(ids) > 1 and d}
    drives = []
    seen_drives = set(drive_totals.keys())
    for r in rows:
        if r["drive"]:
            seen_drives.add(r["drive"])
    for drv in sorted(seen_drives):
        try:
            usage = shutil.disk_usage(drv + "\\")
            drives.append({
                "drive": drv,
                "gamesBytes": drive_totals.get(drv, 0),
                "totalBytes": usage.total,
                "freeBytes": usage.free,
            })
        except Exception:
            drives.append({"drive": drv, "gamesBytes": drive_totals.get(drv, 0), "totalBytes": 0, "freeBytes": 0})

    summary = {
        "scannedAt": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "totalBytes": total_bytes,
        "games": {r["gameId"]: r for r in rows},
        "drives": drives,
        "duplicateDirs": dup_dirs,
    }

    def _apply_storage(target_data):
        by_id = {x["id"]: x for x in target_data.get("games", [])}
        for r in rows:
            tg = by_id.get(r["gameId"])
            if tg:
                tg["installDir"] = r["installDir"]
                tg["storageBytes"] = r["sizeBytes"]
        target_data["storageScanCache"] = summary
        save_data(target_data)

    if data is not None:
        _apply_storage(data)
    else:
        with state_lock:
            _apply_storage(load_data())
    return summary


def get_rtss_fps(target_pid=0):
    """Read live FPS from RivaTuner Statistics Server shared memory (RTSSSharedMemoryV2) if active.
    Does not fabricate values when RTSS is not running."""
    FILE_MAP_READ = 4
    try:
        h_map = ctypes.windll.kernel32.OpenFileMappingW(FILE_MAP_READ, False, "RTSSSharedMemoryV2")
        if not h_map:
            return {"rtssRunning": False, "fps": None}
        try:
            ptr = ctypes.windll.kernel32.MapViewOfFile(h_map, FILE_MAP_READ, 0, 0, 0)
            if not ptr:
                return {"rtssRunning": False, "fps": None}
            try:
                # RTSSSharedMemoryV2 header: dwSignature (4), dwVersion (4), dwAppEntrySize (4), dwAppArrOffset (4), dwAppArrSize (4)
                hdr = (ctypes.c_uint32 * 5).from_address(ptr)
                if hdr[0] != 0x52545353:  # 'RTSS'
                    return {"rtssRunning": False, "fps": None}
                entry_size, arr_offset, arr_size = int(hdr[2]), int(hdr[3]), int(hdr[4])
                if entry_size < 40 or arr_size <= 0 or arr_size > 256:
                    return {"rtssRunning": True, "fps": None}
                best_fps = None
                for i in range(arr_size):
                    base = ptr + arr_offset + (i * entry_size)
                    pid = ctypes.c_uint32.from_address(base).value
                    if not pid:
                        continue
                    # dwTime0(+264), dwTime1(+268), dwFrames(+272), dwFrameTime(+276) in RTSS v2.x
                    if entry_size >= 280:
                        t0 = ctypes.c_uint32.from_address(base + 264).value
                        t1 = ctypes.c_uint32.from_address(base + 268).value
                        frames = ctypes.c_uint32.from_address(base + 272).value
                        span = (t1 - t0) if t1 > t0 else 0
                        if frames > 0 and span > 0:
                            fps = round((frames * 1000.0) / span, 1)
                            if target_pid and pid == target_pid:
                                return {"rtssRunning": True, "fps": fps}
                            if best_fps is None:
                                best_fps = fps
                return {"rtssRunning": True, "fps": best_fps}
            finally:
                ctypes.windll.kernel32.UnmapViewOfFile(ptr)
        finally:
            ctypes.windll.kernel32.CloseHandle(h_map)
    except Exception:
        return {"rtssRunning": False, "fps": None}


def build_state_payload(data):
    out_data = dict(data)
    enriched_games = []
    for g in data.get("games", []):
        gc = dict(g)
        lp = gc.get("launchPath", "")
        gc["exeMissing"] = bool(lp and "://" not in lp and not _cached_path_exists(lp))
        enriched_games.append(gc)
    out_data["games"] = enriched_games
    settings = data.get("settings") or {}
    need_perf = bool(settings.get("showPerfMonitor") or settings.get("enablePerfIntegration"))
    perf = get_system_perf() if need_perf else None
    if perf is not None and settings.get("enablePerfIntegration") and settings.get("perfIncludeRtss", True):
        rtss = get_rtss_fps()
        perf["rtssRunning"] = rtss["rtssRunning"]
        perf["fps"] = rtss["fps"]
    elif perf is not None:
        perf["rtssRunning"] = False
        perf["fps"] = None
    return {
        "data": out_data,
        "live": live_status,
        "rev": _state_rev,
        "perf": perf,
        "undoAvailable": len(_undo_stack) > 0,
        "undoLabel": _undo_stack[-1]["label"] if _undo_stack else "",
        "metadataStatus": _get_metadata_service_status(),
    }

_active_runtime = {
    "session_id": None,
    "game_id": None,
    "start_iso": None,
    "accumulated": 0.0,
    "auto_paused": False,
}


def _recover_interrupted_session(data=None):
    """Recover an interrupted activeSession left by an unexpected exit/crash without double-counting."""
    own_lock = data is None
    if own_lock:
        state_lock.acquire()
    try:
        d = data if data is not None else load_data()
        act = d.get("activeSession")
        if not isinstance(act, dict):
            return False
        gid = (act.get("gameId") or "").strip()
        sid = (act.get("id") or "").strip()
        st_iso = (act.get("startTime") or "").strip()
        end_iso = (act.get("lastCheckpointTime") or "").strip()
        try:
            secs = int(round(float(act.get("accumulatedSeconds") or 0)))
        except (TypeError, ValueError):
            secs = 0
        min_secs = max(1, int((d.get("settings") or {}).get("minSessionSeconds", 5)))
        recovered = False
        if gid and secs >= min_secs and _parse_iso_dt(st_iso):
            g = next((x for x in d.get("games", []) if x.get("id") == gid), None)
            already = sid and any(s.get("id") == sid for s in d.get("sessions", []))
            if g and not already:
                if end_iso:
                    st_dt = _parse_iso_dt(st_iso)
                    end_dt = _parse_iso_dt(end_iso)
                    if not end_dt or end_dt.timestamp() < st_dt.timestamp():
                        end_iso = ""
                g["totalSeconds"] = int(g.get("totalSeconds") or 0) + secs
                if end_iso or st_iso:
                    g["lastPlayed"] = end_iso or st_iso
                d.setdefault("sessions", []).insert(0, {
                    "id": sid or f"sess_{uuid.uuid4().hex[:8]}",
                    "gameId": gid,
                    "startTime": st_iso,
                    "endTime": end_iso,
                    "durationSeconds": secs,
                    "autoPaused": bool(act.get("autoPaused", True)),
                    "sessionType": "recovered",
                })
                recovered = True
        d["activeSession"] = None
        save_data(d)
        return recovered
    finally:
        if own_lock:
            state_lock.release()


def flush_active_session():
    """Save active running session cleanly on orderly window close or process exit."""
    with state_lock:
        sid = _active_runtime.get("session_id")
        gid = _active_runtime.get("game_id")
        st_iso = _active_runtime.get("start_iso")
        secs = int(round(_active_runtime.get("accumulated") or 0.0))
        if not gid or not st_iso:
            return False
        data = load_data()
        min_secs = max(1, int((data.get("settings") or {}).get("minSessionSeconds", 5)))
        if secs >= min_secs:
            g = next((x for x in data.get("games", []) if x.get("id") == gid), None)
            already = sid and any(s.get("id") == sid for s in data.get("sessions", []))
            if g and not already:
                end_iso = datetime.now(timezone.utc).isoformat()
                g["totalSeconds"] = int(g.get("totalSeconds") or 0) + secs
                g["lastPlayed"] = end_iso
                data.setdefault("sessions", []).insert(0, {
                    "id": sid or f"sess_{uuid.uuid4().hex[:8]}",
                    "gameId": gid,
                    "startTime": st_iso,
                    "endTime": end_iso,
                    "durationSeconds": secs,
                    "autoPaused": bool(_active_runtime.get("auto_paused", True)),
                    "sessionType": "auto",
                })
        data["activeSession"] = None
        save_data(data)
        _active_runtime.update({"session_id": None, "game_id": None, "start_iso": None, "accumulated": 0.0})
        return True


atexit.register(flush_active_session)


def tracker_loop():
    global _state_rev
    _recover_interrupted_session()
    active_exe = None
    active_pid = None
    active_game = None
    active_session_id = None
    session_start_iso = None
    accumulated_seconds = 0.0
    last_tick = time.time()
    last_checkpoint = time.time()
    last_perf_sample = 0.0
    is_paused = False
    perf_accum = {"samples": 0, "cpu": 0.0, "ram": 0.0, "gpu": 0.0, "gpuSamples": 0, "fps": 0.0, "fpsSamples": 0}

    while True:
        now = time.time()
        raw_dt = now - last_tick
        # Cap dt to prevent sleep/hibernation clock jumps from inflating playtime
        dt = min(max(raw_dt, 0.0), max(POLL_INTERVAL * 5.0, 15.0))
        last_tick = now

        with state_lock:
            data = load_data()
            settings = data.get("settings") or {}
            tracking_on = settings.get("trackingEnabled", True)
            min_secs = max(1, int(settings.get("minSessionSeconds", 5)))
            running_exe, running_name, detected_path, matched_id, running_pid = (
                find_running_game(data, cached_pid=active_pid, cached_exe=active_exe)
                if tracking_on else (None, None, "", None, None)
            )
            fg_exe = get_foreground_exe() if running_exe else ""
            pause_setting = live_status["pauseOnBlur"]

            if active_game and not any(g["id"] == active_game["id"] for g in data["games"]):
                active_exe = None
                active_pid = None
                active_game = None
                active_session_id = None
                session_start_iso = None
                accumulated_seconds = 0.0
                is_paused = False
                data["activeSession"] = None
                save_data(data)
                _state_rev += 1

            if running_exe and not active_exe:
                active_exe = running_exe
                active_pid = running_pid
                active_game = get_or_create_game(data, running_name, running_exe, detected_path, game_id=matched_id, defer_online=True)
                active_session_id = f"sess_{uuid.uuid4().hex[:8]}"
                session_start_iso = datetime.now(timezone.utc).isoformat()
                accumulated_seconds = 0.0
                last_checkpoint = now
                last_perf_sample = now
                perf_accum = {"samples": 0, "cpu": 0.0, "ram": 0.0, "gpu": 0.0, "gpuSamples": 0, "fps": 0.0, "fpsSamples": 0}
                is_paused = False
                log_history_event(data, "session_start", active_game["id"], active_game["title"], f"Process {running_exe} detected")
                save_data(data)
                if settings.get("autoMinimizeOnLaunch") and main_window:
                    try:
                        if settings.get("minimizeToTray"):
                            ensure_tray_icon()
                            main_window.hide()
                        else:
                            main_window.minimize()
                    except Exception:
                        pass

            elif running_exe and (
                (matched_id and active_game and active_game["id"] == matched_id)
                or (not matched_id and active_exe == running_exe)
            ):
                active_pid = running_pid
                if active_game is None or (matched_id and active_game.get("id") != matched_id):
                    active_game = get_or_create_game(data, running_name, running_exe, detected_path, game_id=matched_id or (active_game["id"] if active_game else None))
                should_pause = pause_setting and (fg_exe != running_exe)
                if should_pause != is_paused:
                    _state_rev += 1
                if should_pause:
                    is_paused = True
                else:
                    is_paused = False
                    accumulated_seconds += dt
                    if settings.get("enablePerfIntegration") and (now - last_perf_sample) >= 10.0:
                        last_perf_sample = now
                        sp = get_system_perf()
                        perf_accum["samples"] += 1
                        perf_accum["cpu"] += float(sp.get("cpu") or 0)
                        perf_accum["ram"] += float(sp.get("ramPct") or 0)
                        if sp.get("gpuUtil") is not None:
                            perf_accum["gpu"] += float(sp["gpuUtil"])
                            perf_accum["gpuSamples"] += 1
                        if settings.get("perfIncludeRtss", True):
                            rt = get_rtss_fps(running_pid or 0)
                            if rt.get("fps") is not None:
                                perf_accum["fps"] += float(rt["fps"])
                                perf_accum["fpsSamples"] += 1
                # Periodic checkpoint every 30s so crashes or power loss preserve progress safely
                if active_game and (now - last_checkpoint) >= 30.0 and round(accumulated_seconds) >= min_secs:
                    data["activeSession"] = {
                        "id": active_session_id,
                        "gameId": active_game["id"],
                        "startTime": session_start_iso,
                        "lastCheckpointTime": datetime.now(timezone.utc).isoformat(),
                        "accumulatedSeconds": round(accumulated_seconds),
                        "autoPaused": pause_setting,
                    }
                    save_data(data)
                    last_checkpoint = now

            elif active_exe and (
                not running_exe
                or (matched_id and active_game and matched_id != active_game["id"])
                or (not matched_id and running_exe != active_exe)
            ):
                final_secs = round(accumulated_seconds)
                if final_secs >= min_secs and active_game:
                    end_iso = datetime.now(timezone.utc).isoformat()
                    active_game = get_or_create_game(data, active_game["title"], game_id=active_game["id"])
                    already = active_session_id and any(s.get("id") == active_session_id for s in data.get("sessions", []))
                    if not already:
                        active_game["totalSeconds"] = int(active_game.get("totalSeconds") or 0) + final_secs
                        active_game["lastPlayed"] = end_iso
                        if settings.get("enablePerfIntegration") and perf_accum["samples"] > 0:
                            n = perf_accum["samples"]
                            active_game["perfStats"] = {
                                "lastCpuAvg": round(perf_accum["cpu"] / n, 1),
                                "lastRamAvg": round(perf_accum["ram"] / n, 1),
                                "lastGpuAvg": round(perf_accum["gpu"] / perf_accum["gpuSamples"], 1) if perf_accum["gpuSamples"] else None,
                                "lastFpsAvg": round(perf_accum["fps"] / perf_accum["fpsSamples"], 1) if perf_accum["fpsSamples"] else None,
                                "samples": n,
                                "updatedAt": datetime.now().strftime("%Y-%m-%d %H:%M"),
                                "source": "NVML + RTSS" if perf_accum["fpsSamples"] else "System Perf",
                            }
                        data["sessions"].insert(0, {
                            "id": active_session_id or f"sess_{uuid.uuid4().hex[:8]}",
                            "gameId": active_game["id"],
                            "startTime": session_start_iso,
                            "endTime": end_iso,
                            "durationSeconds": final_secs,
                            "autoPaused": pause_setting,
                            "sessionType": "auto",
                        })
                        log_history_event(data, "session_end", active_game["id"], active_game["title"], f"Session ended ({final_secs}s)")
                data["activeSession"] = None
                save_data(data)

                active_exe = None
                active_pid = None
                active_game = None
                active_session_id = None
                session_start_iso = None
                accumulated_seconds = 0.0
                is_paused = False
                _state_rev += 1

            _active_runtime.update({
                "session_id": active_session_id,
                "game_id": active_game["id"] if active_game else None,
                "start_iso": session_start_iso,
                "accumulated": accumulated_seconds,
                "auto_paused": pause_setting,
            })
            live_status["activeGame"] = active_game
            live_status["activeExe"] = active_exe
            live_status["isPaused"] = is_paused
            live_status["currentSessionSeconds"] = int(accumulated_seconds)

        time.sleep(POLL_INTERVAL)

# ==========================================
# 6. MULTI-THEME FROSTED GLASS DESKTOP UI
# ==========================================
HTML_PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<link rel="icon" type="image/png" href="/app-icon.png" />
<title>ChronoPlay PC — Launcher, Scanner &amp; Tracker</title>
<style>
  :root {
    --font-ui: "Segoe UI Variable Text", "Segoe UI", -apple-system, BlinkMacSystemFont, system-ui, sans-serif;
    --r-sm: 4px;
    --r-md: 6px;
    --r-lg: 8px;
    --bg-base: #101216;
    --bg-radial: #101216;
    --orb-1: transparent;
    --orb-2: transparent;
    --orb-3: transparent;
    --glass-sidebar: #14171d;
    --glass-panel: #101216;
    --glass-card: #171a21;
    --glass-card-hover: #1e222b;
    --border-glass: rgba(255, 255, 255, 0.08);
    --border-highlight: rgba(255, 255, 255, 0.16);
    --surface-shadow: 0 4px 16px rgba(0, 0, 0, 0.28);
    --text: #d8dce6;
    --text-strong: #f3f5f8;
    --muted: #98a1b2;
    --dim: #687082;
    --accent: #5e6ad2;
    --accent-2: #5e6ad2;
    --green: #22c55e;
    --amber: #eab308;
    --red: #ef4444;
    --input-bg: #13161c;
    --select-opt-bg: #171a21;
    --modal-bg: #181b22;
    --modal-backdrop: rgba(8, 10, 14, 0.68);
    --toast-bg: #1c2029;
    --pill-bg: rgba(255, 255, 255, 0.055);
    --nav-hover: rgba(255, 255, 255, 0.05);
    --nav-active: rgba(94, 106, 210, 0.15);
    --scroll-thumb: rgba(255, 255, 255, 0.14);
  }

  /* THEME: LIGHT DESKTOP (BRIGHT) */
  body[data-theme="iphone"] {
    --bg-base: #f3f4f6;
    --bg-radial: #f3f4f6;
    --glass-sidebar: #ebedf0;
    --glass-panel: #f5f6f8;
    --glass-card: #ffffff;
    --glass-card-hover: #f0f2f5;
    --border-glass: rgba(15, 23, 42, 0.09);
    --border-highlight: rgba(15, 23, 42, 0.18);
    --surface-shadow: 0 4px 14px rgba(15, 23, 42, 0.08);
    --text: #1f2937;
    --text-strong: #111827;
    --muted: #4b5563;
    --dim: #6b7280;
    --accent: #2563eb;
    --accent-2: #2563eb;
    --green: #16a34a;
    --amber: #d97706;
    --red: #dc2626;
    --input-bg: #ffffff;
    --select-opt-bg: #ffffff;
    --modal-bg: #ffffff;
    --modal-backdrop: rgba(15, 23, 42, 0.36);
    --toast-bg: #ffffff;
    --pill-bg: rgba(15, 23, 42, 0.05);
    --nav-hover: rgba(15, 23, 42, 0.05);
    --nav-active: rgba(37, 99, 235, 0.1);
    --scroll-thumb: rgba(15, 23, 42, 0.18);
  }

  /* THEME: LIGHT DESKTOP (DIMMED) */
  body[data-theme="dimlight"] {
    --bg-base: #cbd2dd;
    --bg-radial: #cbd2dd;
    --glass-sidebar: #bfc7d4;
    --glass-panel: #cdd4df;
    --glass-card: #dadfe8;
    --glass-card-hover: #e3e7ee;
    --border-glass: rgba(15, 23, 42, 0.12);
    --border-highlight: rgba(15, 23, 42, 0.22);
    --surface-shadow: 0 4px 14px rgba(15, 23, 42, 0.1);
    --text: #1e293b;
    --text-strong: #0f172a;
    --muted: #475569;
    --dim: #5a697f;
    --accent: #2563eb;
    --accent-2: #2563eb;
    --green: #15803d;
    --amber: #b45309;
    --red: #dc2626;
    --input-bg: #e1e5ed;
    --select-opt-bg: #dadfe8;
    --modal-bg: #dadfe8;
    --modal-backdrop: rgba(15, 23, 42, 0.4);
    --toast-bg: #e1e5ed;
    --pill-bg: rgba(15, 23, 42, 0.07);
    --nav-hover: rgba(15, 23, 42, 0.06);
    --nav-active: rgba(37, 99, 235, 0.14);
    --scroll-thumb: rgba(15, 23, 42, 0.22);
  }

  /* THEME: GRAPHITE DARK */
  body[data-theme="dark"] {
    --bg-base: #0d0e10;
    --bg-radial: #0d0e10;
    --glass-sidebar: #131417;
    --glass-panel: #0e0f12;
    --glass-card: #17191d;
    --glass-card-hover: #1e2127;
    --border-glass: rgba(255, 255, 255, 0.075);
    --border-highlight: rgba(255, 255, 255, 0.15);
    --accent: #3b82f6;
    --accent-2: #3b82f6;
    --input-bg: #121316;
    --select-opt-bg: #17191d;
    --modal-bg: #17191d;
    --toast-bg: #1b1d22;
    --nav-active: rgba(59, 130, 246, 0.14);
  }

  /* THEME: ROSE & CYAN ACCENT */
  body[data-theme="cyberpunk"] {
    --bg-base: #101116; --bg-radial: #101116;
    --glass-sidebar: #14151c; --glass-panel: #101116; --glass-card: #181a22;
    --accent: #d946ef; --accent-2: #d946ef;
    --nav-active: rgba(217, 70, 239, 0.14);
  }
  /* THEME: EMERALD ACCENT */
  body[data-theme="emerald"] {
    --bg-base: #0e1211; --bg-radial: #0e1211;
    --glass-sidebar: #121715; --glass-panel: #0e1211; --glass-card: #161c1a;
    --accent: #10b981; --accent-2: #10b981;
    --nav-active: rgba(16, 185, 129, 0.14);
  }
  /* THEME: AMBER ACCENT */
  body[data-theme="amber"] {
    --bg-base: #12100e; --bg-radial: #12100e;
    --glass-sidebar: #171412; --glass-panel: #12100e; --glass-card: #1d1916;
    --accent: #d97706; --accent-2: #d97706;
    --nav-active: rgba(217, 119, 6, 0.15);
  }
  /* THEME: TRANSLUCENT GLASS (OS ACRYLIC) */
  body[data-theme="transparent"] {
    --bg-base: transparent;
    --bg-radial: transparent;
    --glass-sidebar: rgba(16, 18, 24, 0.42);
    --glass-panel: rgba(14, 16, 22, 0.24);
    --glass-card: rgba(24, 27, 36, 0.48);
    --glass-card-hover: rgba(36, 40, 52, 0.62);
    --border-glass: rgba(255, 255, 255, 0.14);
    --border-highlight: rgba(255, 255, 255, 0.28);
    --surface-shadow: 0 8px 24px rgba(0, 0, 0, 0.24);
    --text: #eceff4;
    --text-strong: #ffffff;
    --muted: #cbd5e1;
    --dim: #94a3b8;
    --accent: #38bdf8;
    --accent-2: #38bdf8;
    --input-bg: rgba(16, 20, 30, 0.52);
    --select-opt-bg: #141822;
    --modal-bg: rgba(20, 23, 32, 0.86);
    --modal-backdrop: rgba(8, 10, 16, 0.46);
    --toast-bg: rgba(20, 23, 32, 0.9);
    --pill-bg: rgba(255, 255, 255, 0.08);
    --nav-hover: rgba(255, 255, 255, 0.08);
    --nav-active: rgba(56, 189, 248, 0.18);
    --scroll-thumb: rgba(255, 255, 255, 0.22);
  }
  body[data-theme="transparent"], html:has(body[data-theme="transparent"]) {
    background: transparent !important;
  }
  body[data-theme="transparent"] .ambient-canvas {
    background: rgba(10, 14, 22, 0.08) !important;
  }
  body[data-theme="transparent"] .sidebar,
  body[data-theme="transparent"] .center-pane,
  body[data-theme="transparent"] .right-panel {
    backdrop-filter: blur(22px) saturate(150%);
  }

  * { box-sizing: border-box; margin: 0; padding: 0; user-select: none; }
  html, body {
    height: 100vh; width: 100vw; overflow: hidden;
    font-family: var(--font-ui);
    font-size: 13px;
    line-height: 1.42;
    -webkit-font-smoothing: antialiased;
    text-rendering: optimizeLegibility;
    background: var(--bg-base); color: var(--text);
    transition: background 0.18s ease, color 0.18s ease;
  }
  button, input, select, textarea { font-family: inherit; }

  .ambient-canvas {
    position: fixed; inset: 0; z-index: 0; pointer-events: none; overflow: hidden;
    background: var(--bg-base);
  }
  .custom-bg-layer {
    position: absolute; inset: -24px; background-size: cover; background-position: center;
    opacity: 0; transition: opacity 0.3s ease, filter 0.2s ease;
    filter: blur(18px); transform: scale(1.04);
  }
  .custom-bg-dim {
    position: absolute; inset: 0; background: var(--bg-base);
    opacity: 0; transition: opacity 0.2s ease;
  }
  .orb { display: none; }

  body.perf-saver * { animation: none !important; transition: none !important; }
  body.perf-saver .sidebar,
  body.perf-saver .center-pane,
  body.perf-saver .right-panel,
  body.perf-saver .tool-popover,
  body.perf-saver .modal,
  body.perf-saver .ctx-menu,
  body.perf-saver .bulk-bar {
    backdrop-filter: none !important;
  }

  ::-webkit-scrollbar { width: 6px; height: 6px; }
  ::-webkit-scrollbar-track { background: transparent; }
  ::-webkit-scrollbar-thumb { background: var(--scroll-thumb); border-radius: 3px; }

  /* 3-COLUMN DESKTOP SHELL */
  .app-shell {
    position: relative; z-index: 1;
    display: grid; grid-template-columns: 208px 1fr 308px; height: 100vh;
  }

  /* LEFT NAVIGATION RAIL */
  .sidebar {
    background: var(--glass-sidebar);
    border-right: 1px solid var(--border-glass);
    padding: 14px 10px 12px;
    display: flex; flex-direction: column; justify-content: space-between;
    overflow-y: auto; overflow-x: hidden;
  }
  .brand {
    display: flex; align-items: center; gap: 8px;
    padding: 2px 6px 12px; margin-bottom: 6px;
    border-bottom: 1px solid var(--border-glass);
  }
  .brand-title { font-size: 14px; font-weight: 600; letter-spacing: -0.015em; color: var(--text-strong); }
  .brand-ver { font-size: 11px; color: var(--dim); margin-left: auto; font-variant-numeric: tabular-nums; }

  .nav-group {
    margin-top: 8px; padding-top: 8px; border-top: 1px solid var(--border-glass);
    display: flex; flex-direction: column; gap: 2px;
  }
  .nav-group.nav-primary { margin-top: 2px; padding-top: 0; border-top: none; }
  .nav-label {
    font-size: 11px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.06em;
    color: var(--dim); padding: 2px 8px 5px;
    display: flex; justify-content: space-between; align-items: center;
  }
  .nav-add-btn {
    width: 18px; height: 18px; border-radius: var(--r-sm);
    border: 1px solid transparent; background: transparent; color: var(--dim);
    font-size: 14px; line-height: 1; display: grid; place-items: center; cursor: pointer;
    transition: background 0.12s ease, color 0.12s ease, border-color 0.12s ease;
  }
  .nav-add-btn:hover { background: var(--nav-hover); color: var(--text-strong); border-color: var(--border-glass); }
  .nav-btn {
    position: relative;
    display: flex; align-items: center; justify-content: space-between; width: 100%; text-align: left;
    background: transparent; border: 1px solid transparent; color: var(--muted);
    padding: 6px 9px; border-radius: var(--r-md); font-size: 13px; font-weight: 500; cursor: pointer;
    transition: background 0.12s ease, color 0.12s ease, border-color 0.12s ease;
    gap: 6px;
  }
  .nav-btn:hover { background: var(--nav-hover); color: var(--text-strong); }
  .nav-btn:focus-visible { outline: 1.5px solid var(--accent); outline-offset: -1px; }
  .nav-btn.active {
    background: var(--nav-active); color: var(--text-strong); font-weight: 600;
    border-color: var(--border-glass);
  }
  .nav-btn.active:hover { background: var(--nav-active); }
  .nav-btn.active::before {
    content: ""; position: absolute; left: 0; top: 5px; bottom: 5px; width: 3px;
    border-radius: 0 2px 2px 0; background: var(--accent);
  }
  .nav-left-inner { display: flex; align-items: center; gap: 7px; min-width: 0; }
  .nav-right { display: flex; align-items: center; gap: 5px; flex-shrink: 0; }
  .nav-del {
    opacity: 0; font-size: 11px; color: var(--dim); padding: 0 4px; border-radius: 3px; transition: 0.12s;
  }
  .nav-btn:hover .nav-del { opacity: 1; }
  .nav-del:hover { color: var(--red); background: rgba(239,68,68,0.16); }
  .badge-count {
    font-size: 11px; padding: 1px 6px; border-radius: var(--r-sm);
    color: var(--dim); font-weight: 500; font-variant-numeric: tabular-nums;
    transition: color 0.12s ease, background 0.12s ease;
  }
  .nav-btn:hover .badge-count { color: var(--muted); }
  .nav-btn.active .badge-count { color: var(--text-strong); background: var(--pill-bg); font-weight: 600; }

  .theme-dots { display: flex; gap: 6px; padding: 5px 8px; align-items: center; flex-wrap: wrap; }
  .theme-dot {
    width: 15px; height: 15px; border-radius: var(--r-sm); cursor: pointer;
    border: 1px solid var(--border-highlight); transition: border-color 0.12s;
  }
  .theme-dot:hover { border-color: var(--text-strong); }
  .theme-dot.active { outline: 2px solid var(--accent); outline-offset: 1px; }

  .sidebar-footer { display: flex; flex-direction: column; gap: 6px; padding-top: 10px; border-top: 1px solid var(--border-glass); }
  .credit-link {
    background: none; border: none; padding: 3px 2px 0; cursor: pointer;
    font-family: inherit; font-size: 11px; font-weight: 500;
    text-align: center; width: 100%; color: var(--dim);
    transition: color 0.14s ease;
  }
  .credit-link:hover { color: var(--text); }

  .btn {
    background: var(--glass-card); color: var(--text);
    border: 1px solid var(--border-glass);
    padding: 6px 10px; border-radius: var(--r-md); font-size: 12px; font-weight: 500; cursor: pointer;
    transition: background 0.12s ease, border-color 0.12s ease, color 0.12s ease;
    display: inline-flex; align-items: center; justify-content: center; gap: 5px;
    font-family: inherit; white-space: nowrap;
  }
  .btn:hover { background: var(--glass-card-hover); border-color: var(--border-highlight); color: var(--text-strong); }
  .btn.primary {
    background: var(--accent); border-color: transparent; font-weight: 600; color: #fff;
  }
  .btn.primary:hover { filter: brightness(1.08); color: #fff; border-color: transparent; }
  .btn.play {
    background: #16a34a; border: 1px solid rgba(255,255,255,0.14);
    font-weight: 600; color: #fff; padding: 5px 11px; font-size: 11.5px;
  }
  .btn.play:hover { background: #15803d; color: #fff; }
  .btn.play.running {
    background: rgba(34,197,94,0.14); border: 1px solid rgba(34,197,94,0.38);
    color: var(--green); cursor: default;
  }
  .btn.ghost-sm {
    padding: 4px 8px; font-size: 11.5px; color: var(--muted);
    background: transparent; border-color: var(--border-glass);
  }
  .btn.ghost-sm:hover { background: var(--glass-card-hover); color: var(--text-strong); }
  .btn.warn-btn {
    background: rgba(234,179,8,0.14); border: 1px solid rgba(234,179,8,0.4);
    color: var(--amber); font-weight: 600; padding: 5px 9px; font-size: 11.5px;
  }
  .btn.warn-btn:hover { background: rgba(234,179,8,0.24); color: var(--text-strong); }
  .btn.danger {
    background: rgba(239,68,68,0.12); border: 1px solid rgba(239,68,68,0.32);
    color: var(--red); font-weight: 600;
  }
  .btn.danger:hover { background: var(--red); border-color: var(--red); color: #fff; }

  /* CENTER WORKSPACE */
  .center-pane {
    position: relative; padding: 12px 18px 14px;
    display: flex; flex-direction: column; gap: 12px;
    height: 100vh; overflow: hidden;
    background: var(--glass-panel);
  }
  .center-scroll {
    flex: 1; overflow-y: auto; padding-right: 4px; padding-bottom: 42px;
    display: flex; flex-direction: column; gap: 18px; min-height: 0;
  }

  /* DESKTOP TOOLBAR */
  .top-toolbar {
    display: flex; align-items: center; justify-content: space-between; gap: 10px;
    flex-shrink: 0; position: relative;
    padding-bottom: 11px; border-bottom: 1px solid var(--border-glass);
  }
  .toolbar-left { display: flex; align-items: center; gap: 8px; flex: 1; min-width: 0; }
  .search-pill-wrap {
    display: flex; align-items: center; gap: 7px; flex: 1; max-width: 340px; height: 33px;
    background: var(--input-bg); border: 1px solid var(--border-glass);
    border-radius: var(--r-md); padding: 0 10px; transition: border-color 0.14s ease;
  }
  .search-pill-wrap:focus-within { border-color: var(--accent); }
  .search-input {
    border: none; background: transparent; color: var(--text-strong);
    font-size: 12.5px; width: 100%; user-select: text; font-family: inherit;
  }
  .search-input::placeholder { color: var(--dim); }
  .search-input:focus { outline: none; }

  .toolbar-icon-group {
    display: flex; align-items: center; gap: 5px; flex-shrink: 0;
  }
  .tool-square-btn {
    position: relative;
    width: 33px; height: 33px; border-radius: var(--r-md);
    background: transparent; border: 1px solid var(--border-glass);
    color: var(--muted); display: grid; place-items: center; cursor: pointer;
    transition: background 0.12s ease, border-color 0.12s ease, color 0.12s ease;
  }
  .tool-square-btn:hover {
    background: var(--glass-card-hover); color: var(--text-strong); border-color: var(--border-highlight);
  }
  .tool-square-btn:active { background: var(--pill-bg); }
  .tool-square-btn:focus-visible { outline: 2px solid var(--accent); outline-offset: 1px; }
  .tool-square-btn.active,
  .tool-square-btn.has-filter,
  .tool-square-btn.has-sort,
  .tool-square-btn.is-open {
    background: var(--nav-active); border-color: var(--accent); color: var(--text-strong);
  }
  .tool-square-btn.has-filter svg,
  .tool-square-btn.has-sort svg { color: var(--accent); }
  .tool-dot {
    position: absolute; top: 4px; right: 4px; width: 5px; height: 5px;
    border-radius: 50%; background: var(--accent); display: none;
  }
  .tool-square-btn.has-filter .tool-dot,
  .tool-square-btn.has-sort .tool-dot { display: block; }
  .tool-square-btn[data-tip]::after {
    content: attr(data-tip);
    position: absolute; top: calc(100% + 7px); right: 0; z-index: 55;
    pointer-events: none; white-space: nowrap;
    padding: 4px 8px; border-radius: var(--r-sm);
    background: var(--toast-bg); color: var(--text-strong);
    border: 1px solid var(--border-highlight); box-shadow: 0 4px 12px rgba(0, 0, 0, 0.22);
    font-size: 11px; font-weight: 500; line-height: 1.3;
    opacity: 0; transform: translateY(-2px);
    transition: opacity 0.12s ease 0.14s, transform 0.12s ease 0.14s;
  }
  .tool-square-btn[data-tip]:hover::after,
  .tool-square-btn[data-tip]:focus-visible::after {
    opacity: 1; transform: translateY(0);
  }
  .tool-square-btn.is-open[data-tip]::after { opacity: 0; }

  .tool-popover {
    position: absolute; top: 41px; right: 0; z-index: 45;
    width: 248px; padding: 11px; border-radius: var(--r-lg);
    background: var(--modal-bg);
    border: 1px solid var(--border-highlight); box-shadow: var(--surface-shadow);
    display: none; flex-direction: column; gap: 8px;
  }
  .tool-popover.open { display: flex; }
  .pop-title { font-size: 11px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.05em; color: var(--dim); }
  .pop-option {
    display: flex; align-items: center; justify-content: space-between;
    padding: 6px 8px; border-radius: var(--r-sm); font-size: 12.5px; cursor: pointer;
    background: transparent; border: 1px solid transparent; color: var(--text); width: 100%; text-align: left; font-family: inherit;
  }
  .pop-option:hover { background: var(--nav-hover); }
  .pop-option.active { background: var(--nav-active); border-color: rgba(94,106,210,0.4); font-weight: 600; color: var(--text-strong); }
  .select-input {
    width: 100%; background: var(--input-bg); color: var(--text-strong);
    border: 1px solid var(--border-glass); border-radius: var(--r-md);
    padding: 5px 8px; font-size: 12.5px; font-family: inherit; cursor: pointer; height: 31px;
  }
  .select-input option { background: var(--select-opt-bg); color: var(--text-strong); }

  /* QUICK ADD INLINE DRAWER */
  .quick-add-drawer {
    display: none; align-items: center; gap: 7px; flex-wrap: wrap;
    padding: 8px 10px; border-radius: var(--r-md);
    background: var(--glass-card); border: 1px solid var(--border-highlight);
    flex-shrink: 0;
  }
  .quick-add-drawer.open { display: flex; }
  .quick-add-drawer input {
    background: var(--input-bg); color: var(--text-strong);
    border: 1px solid var(--border-glass); border-radius: var(--r-sm);
    padding: 5px 8px; font-size: 12.5px; font-family: inherit; user-select: text; height: 30px;
  }
  .quick-add-drawer input:focus { outline: none; border-color: var(--accent); }

  .lib-subheader {
    display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-shrink: 0;
  }
  .lib-subheader h2 { font-size: 15.5px; font-weight: 600; letter-spacing: -0.015em; color: var(--text-strong); }
  .active-filters-strip { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
  .filter-chip {
    font-size: 11px; padding: 2px 7px; border-radius: var(--r-sm);
    background: var(--nav-active); border: 1px solid var(--accent); color: var(--text-strong);
    display: inline-flex; align-items: center; gap: 5px; cursor: pointer;
  }

  /* GAME COVER-ART GRID */
  .game-grid {
    display: grid; grid-template-columns: repeat(auto-fill, minmax(230px, 1fr));
    gap: 12px; align-content: start; justify-content: start;
  }
  .game-grid.size-1 { grid-template-columns: minmax(250px, 340px); justify-content: start; }
  .game-grid.size-few { grid-template-columns: repeat(auto-fill, minmax(245px, 300px)); gap: 14px; }
  .game-grid.size-med { grid-template-columns: repeat(auto-fill, minmax(225px, 1fr)); gap: 12px; }
  .game-grid.size-dense { grid-template-columns: repeat(auto-fill, minmax(185px, 1fr)); gap: 10px; }
  body[data-card-size="compact"] .game-grid { grid-template-columns: repeat(auto-fill, minmax(185px, 1fr)); gap: 10px; }
  body[data-card-size="balanced"] .game-grid { grid-template-columns: repeat(auto-fill, minmax(230px, 1fr)); gap: 12px; }
  body[data-card-size="large"] .game-grid { grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 14px; }

  .game-card {
    position: relative;
    aspect-ratio: 16 / 9.2;
    border-radius: var(--r-lg); overflow: hidden;
    background: var(--glass-card);
    border: 1px solid var(--border-glass);
    transition: border-color 0.14s ease, box-shadow 0.14s ease;
    cursor: pointer;
  }
  body[data-card-style="sharp"] .game-card { border-radius: var(--r-sm); }
  body[data-card-style="neon"] .game-card { border-color: var(--accent); }
  .game-card:hover {
    border-color: var(--border-highlight);
    box-shadow: 0 6px 18px rgba(0, 0, 0, 0.32);
  }
  .game-card.selected, .game-list-row.selected {
    border-color: var(--accent);
    box-shadow: 0 0 0 1px var(--accent);
  }
  .select-check {
    position: absolute; top: 8px; right: 8px; z-index: 4;
    width: 20px; height: 20px; border-radius: var(--r-sm);
    background: var(--accent); color: #fff; font-size: 11px; font-weight: 700;
    display: none; place-items: center;
  }
  .game-card.selected .select-check { display: grid; }
  .game-card.selected .fav-btn { display: none; }

  /* EMPTY / WELCOME STATE */
  .center-scroll.is-empty {
    justify-content: center; align-items: center;
    padding-bottom: 6vh; gap: 0;
  }
  .center-scroll.is-empty #gameList,
  .center-scroll.is-empty #libraryShelves { display: none !important; }
  .empty-welcome {
    display: none; flex-direction: column; align-items: stretch; justify-content: center;
    text-align: left; padding: 28px 30px; margin: auto; width: 100%; max-width: 560px;
    border-radius: var(--r-lg); background: var(--glass-card); border: 1px solid var(--border-glass);
    gap: 16px;
  }
  .empty-welcome.show { display: flex; }
  .empty-welcome-head {
    display: flex; align-items: flex-start; gap: 14px;
  }
  .empty-welcome-icon {
    width: 40px; height: 40px; border-radius: var(--r-md); object-fit: cover; flex-shrink: 0;
    border: 1px solid var(--border-glass);
  }
  .empty-welcome-title {
    font-size: 17px; font-weight: 600; color: var(--text-strong); letter-spacing: -0.015em; line-height: 1.25;
  }
  .empty-welcome-desc {
    font-size: 12.5px; color: var(--muted); line-height: 1.55; margin-top: 5px;
  }
  .empty-welcome-actions {
    display: flex; align-items: center; gap: 9px; flex-wrap: wrap;
  }
  .empty-welcome-actions .btn { padding: 7px 15px; font-size: 12.5px; }
  .empty-welcome-hint {
    display: flex; align-items: center; gap: 8px;
    padding-top: 13px; border-top: 1px solid var(--border-glass);
    font-size: 11.5px; color: var(--dim);
  }

  /* QUICK LAUNCH SIDEBAR LIST */
  .ql-item {
    position: relative; display: flex; align-items: center; justify-content: space-between;
    padding: 5px 8px; border-radius: var(--r-md); gap: 6px;
    color: var(--muted); transition: background 0.12s ease, color 0.12s ease; cursor: pointer;
    border: 1px solid transparent;
  }
  .ql-item:hover { background: var(--nav-hover); color: var(--text-strong); }
  .ql-item.dragging { opacity: 0.45; }
  .ql-actions { display: none; align-items: center; gap: 2px; flex-shrink: 0; }
  .ql-item:hover .ql-actions { display: flex; }
  .ql-item:hover .ql-kbd { display: none; }
  .ql-btn {
    width: 19px; height: 19px; border-radius: var(--r-sm); border: 1px solid var(--border-glass);
    background: var(--glass-card); color: var(--text); font-size: 9.5px;
    display: grid; place-items: center; cursor: pointer;
  }
  .ql-btn:hover { background: var(--accent); border-color: var(--accent); color: #fff; }
  .ql-btn.del:hover { background: var(--red); border-color: var(--red); color: #fff; }

  /* RIGHT-CLICK CONTEXT MENU */
  .ctx-menu {
    position: fixed; z-index: 95; min-width: 196px; padding: 4px;
    border-radius: var(--r-md); background: var(--modal-bg);
    border: 1px solid var(--border-highlight); box-shadow: var(--surface-shadow);
    display: none; flex-direction: column; gap: 1px;
  }
  .ctx-menu.open { display: flex; }
  .ctx-item {
    display: flex; align-items: center; gap: 8px; width: 100%; text-align: left;
    padding: 6px 9px; border-radius: var(--r-sm); border: none; background: transparent;
    color: var(--text); font-size: 12px; font-weight: 500; cursor: pointer; font-family: inherit;
  }
  .ctx-item:hover { background: var(--nav-active); color: var(--text-strong); }
  .ctx-item.danger { color: var(--red); }
  .ctx-item.danger:hover { background: rgba(239,68,68,0.14); color: var(--red); }
  .ctx-sep { height: 1px; background: var(--border-glass); margin: 3px 5px; }

  /* BULK SELECTION BAR & DRAG-DROP OVERLAY */
  .bulk-bar {
    position: absolute; left: 18px; right: 18px; bottom: 14px; z-index: 25;
    display: none; align-items: center; justify-content: space-between; gap: 10px;
    padding: 8px 12px; border-radius: var(--r-md);
    background: var(--modal-bg);
    border: 1px solid var(--accent); box-shadow: var(--surface-shadow);
  }
  .bulk-bar.open { display: flex; }
  .drop-overlay {
    position: fixed; inset: 0; z-index: 99; display: none; place-items: center;
    background: var(--modal-backdrop); pointer-events: none;
  }
  .drop-overlay.open { display: grid; }
  .drop-box {
    padding: 28px 42px; border-radius: var(--r-lg); text-align: center;
    background: var(--modal-bg); border: 1.5px dashed var(--accent);
    box-shadow: var(--surface-shadow); color: var(--text-strong);
  }

  /* DEDICATED FULL SETTINGS PAGE (PREFERENCES SHELL) */
  .settings-page {
    flex: 1; display: none; flex-direction: column; gap: 12px; min-height: 0; overflow: hidden;
  }
  .settings-page.open { display: flex; }
  .settings-shell {
    flex: 1; display: grid; grid-template-columns: 170px 1fr; gap: 0; min-height: 0; overflow: hidden;
    border: 1px solid var(--border-glass); border-radius: var(--r-lg); background: var(--glass-card);
  }
  .settings-nav {
    display: flex; flex-direction: column; gap: 2px; padding: 10px 8px;
    border-right: 1px solid var(--border-glass); background: var(--glass-sidebar);
    overflow-y: auto;
  }
  .settings-nav-btn {
    width: 100%; text-align: left; padding: 6px 10px; border-radius: var(--r-md);
    border: 1px solid transparent; background: transparent; color: var(--muted);
    font-size: 12.5px; font-weight: 500; cursor: pointer; font-family: inherit; transition: background 0.12s, color 0.12s;
  }
  .settings-nav-btn:hover { background: var(--nav-hover); color: var(--text-strong); }
  .settings-nav-btn.active { background: var(--nav-active); color: var(--text-strong); font-weight: 600; }
  .settings-body {
    padding: 10px 18px 18px;
    overflow-y: auto; display: flex; flex-direction: column; gap: 0;
  }
  .game-cover-img {
    position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; display: block;
    transition: transform 0.24s ease, filter 0.18s ease;
  }
  .game-card:hover .game-cover-img { transform: scale(1.025); filter: brightness(0.92); }
  .game-cover-fallback {
    position: absolute; inset: 0; display: grid; place-items: center;
    font-size: 24px; font-weight: 700; letter-spacing: 0.5px; color: var(--muted);
    background: var(--glass-sidebar);
  }
  .game-cover-shade {
    position: absolute; inset: 0; pointer-events: none;
    background: linear-gradient(180deg, rgba(10,12,16,0.16) 0%, transparent 32%, rgba(10,12,16,0.9) 100%);
  }
  .card-top-row {
    position: absolute; top: 8px; left: 8px; right: 8px; z-index: 3;
    display: flex; justify-content: space-between; align-items: center; gap: 6px;
  }
  .status-badge {
    display: inline-flex; align-items: center; gap: 5px;
    padding: 2px 7px; border-radius: var(--r-sm);
    background: rgba(14, 16, 22, 0.84);
    border: 1px solid rgba(255, 255, 255, 0.14);
    color: #e2e8f0; font-size: 11px; font-weight: 600; letter-spacing: 0.02em; text-transform: uppercase;
  }
  .status-badge .s-dot { width: 5px; height: 5px; border-radius: 50%; background: currentColor; }
  .status-badge.running { background: rgba(20, 83, 45, 0.88); border-color: rgba(34, 197, 94, 0.55); color: #86efac; }
  .status-badge.paused { background: rgba(113, 63, 18, 0.88); border-color: rgba(234, 179, 8, 0.55); color: #fde047; }
  .status-badge.missing { background: rgba(127, 29, 29, 0.88); border-color: rgba(239, 68, 68, 0.55); color: #fca5a5; }
  .status-badge.unplayed { background: rgba(18, 22, 30, 0.8); border-color: rgba(148, 163, 184, 0.28); color: #cbd5e1; }
  .status-badge.ready { background: rgba(14, 16, 22, 0.78); border-color: rgba(255, 255, 255, 0.16); color: #f1f5f9; }

  .fav-btn {
    height: 25px; padding: 0 7px; border-radius: var(--r-sm);
    background: rgba(14, 16, 22, 0.78);
    border: 1px solid rgba(255, 255, 255, 0.15); color: rgba(255, 255, 255, 0.86);
    display: inline-flex; align-items: center; gap: 4px; cursor: pointer; transition: 0.12s;
    font-size: 11px; font-weight: 600; font-family: inherit;
  }
  .fav-btn .fav-label { display: none; }
  .game-card:hover .fav-btn .fav-label, .fav-btn.active .fav-label { display: inline; }
  .fav-btn:hover { background: rgba(14, 16, 22, 0.94); color: #fff; border-color: rgba(255,255,255,0.34); }
  .fav-btn.active { background: var(--accent); border-color: transparent; color: #fff; }

  .card-bottom {
    position: absolute; left: 11px; right: 11px; bottom: 9px; z-index: 3;
    display: flex; align-items: flex-end; justify-content: space-between; gap: 8px;
  }
  .card-title-block { min-width: 0; flex: 1; }
  .game-title {
    font-weight: 600; font-size: 14px; line-height: 1.3; letter-spacing: -0.01em; color: #ffffff;
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  }
  .card-meta {
    font-size: 11.5px; color: rgba(226, 232, 240, 0.84); margin-top: 2px;
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  }
  .card-hover-play {
    opacity: 0; transition: opacity 0.14s ease; flex-shrink: 0;
  }
  .game-card:hover .card-hover-play,
  .game-card.force-actions .card-hover-play { opacity: 1; }

  /* COMPACT LIST VIEW */
  .game-list-view { display: flex; flex-direction: column; gap: 4px; }
  .game-list-row {
    display: flex; align-items: center; gap: 11px; padding: 7px 10px;
    border-radius: var(--r-md); background: var(--glass-card); border: 1px solid var(--border-glass);
    cursor: pointer; transition: background 0.12s, border-color 0.12s;
  }
  .game-list-row:hover { background: var(--glass-card-hover); border-color: var(--border-highlight); }
  .list-thumb {
    width: 68px; height: 38px; border-radius: var(--r-sm); object-fit: cover; flex-shrink: 0;
    background: var(--pill-bg); border: 1px solid var(--border-glass);
    display: grid; place-items: center; font-weight: 700; font-size: 11px; color: var(--accent);
  }
  .list-info { flex: 1; min-width: 0; }
  .list-title { font-weight: 600; font-size: 13.5px; color: var(--text-strong); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .list-sub { font-size: 11.5px; color: var(--muted); margin-top: 2px; }

  /* SHELVES BELOW LIBRARY */
  .shelf-section {
    display: flex; flex-direction: column; gap: 8px;
    padding-top: 12px; border-top: 1px solid var(--border-glass);
  }
  .shelf-head { display: flex; justify-content: space-between; align-items: baseline; }
  .shelf-head h3 { font-size: 13px; font-weight: 600; color: var(--text-strong); }
  .shelf-sub { font-size: 11.5px; color: var(--dim); }
  .shelf-row {
    display: grid; grid-template-columns: repeat(auto-fill, minmax(190px, 1fr)); gap: 8px;
  }
  .shelf-mini-card {
    display: flex; align-items: center; gap: 9px; padding: 7px 8px; border-radius: var(--r-md);
    background: var(--glass-card); border: 1px solid var(--border-glass);
    cursor: pointer; transition: background 0.12s, border-color 0.12s;
  }
  .shelf-mini-card:hover { background: var(--glass-card-hover); border-color: var(--border-highlight); }
  .shelf-mini-img {
    width: 52px; height: 30px; border-radius: var(--r-sm); object-fit: cover; flex-shrink: 0;
    background: var(--pill-bg); display: grid; place-items: center; font-weight: 700; font-size: 10.5px; color: var(--accent);
  }

  /* DEDICATED GAME DETAILS VIEW */
  .details-view {
    flex: 1; overflow-y: auto; padding-right: 4px; padding-bottom: 24px;
    display: none; flex-direction: column; gap: 14px; min-height: 0;
  }
  .details-view.open { display: flex; }
  .details-topbar {
    display: flex; align-items: center; justify-content: space-between; gap: 10px;
    padding-bottom: 10px; border-bottom: 1px solid var(--border-glass);
  }
  .details-hero {
    position: relative; border-radius: var(--r-lg); overflow: hidden; min-height: 215px;
    border: 1px solid var(--border-glass);
    display: flex; flex-direction: column; justify-content: flex-end; padding: 18px;
    background: var(--glass-card);
  }
  .details-hero-img {
    position: absolute; inset: 0; width: 100%; height: 100%;
    object-fit: cover; object-position: center 22%; opacity: 0.85;
  }
  .details-hero-grad {
    position: absolute; inset: 0;
    background: linear-gradient(180deg, rgba(10,12,16,0.08) 0%, rgba(10,12,16,0.45) 48%, rgba(10,12,16,0.92) 100%);
  }
  .details-hero-body { position: relative; z-index: 2; display: flex; flex-direction: column; gap: 10px; }
  .details-title-row { display: flex; align-items: flex-end; gap: 13px; }
  .details-icon {
    width: 50px; height: 50px; border-radius: var(--r-md); object-fit: cover; flex-shrink: 0;
    border: 1px solid rgba(255,255,255,0.22); background: rgba(16,18,24,0.85);
    display: grid; place-items: center; font-size: 18px; font-weight: 700; color: #fff;
  }
  .details-icon.poster { width: 62px; height: 92px; border-radius: var(--r-md); }
  .details-icon.wide-thumb { width: 88px; height: 50px; border-radius: var(--r-md); }
  .details-title { font-size: 20px; font-weight: 600; letter-spacing: -0.015em; color: #fff; }
  .details-pills { display: flex; flex-wrap: wrap; gap: 5px; margin-top: 4px; align-items: center; }
  .tag-pill {
    font-size: 11px; padding: 2px 7px; border-radius: var(--r-sm);
    background: rgba(255,255,255,0.11); border: 1px solid rgba(255,255,255,0.16); color: #f1f5f9;
  }
  .details-actions { display: flex; flex-wrap: wrap; align-items: center; gap: 7px; }
  .details-actions .btn.play-lg { padding: 7px 18px; font-size: 12.5px; border-radius: var(--r-md); }
  .details-actions .btn-glass-dark {
    background: rgba(18,20,26,0.72); border: 1px solid rgba(255,255,255,0.2); color: #f1f5f9;
  }
  .details-actions .btn-glass-dark:hover { background: rgba(28,32,42,0.9); color: #fff; }

  .details-stats-bar {
    display: grid; grid-template-columns: repeat(4, 1fr);
    border: 1px solid var(--border-glass); border-radius: var(--r-md); background: var(--glass-card);
  }
  .d-stat-box { padding: 10px 13px; border-right: 1px solid var(--border-glass); }
  .d-stat-box:last-child { border-right: none; }
  .d-stat-val { font-size: 15.5px; font-weight: 600; color: var(--text-strong); margin-top: 2px; font-variant-numeric: tabular-nums; }
  .d-stat-lbl { font-size: 11px; text-transform: uppercase; letter-spacing: 0.04em; color: var(--dim); font-weight: 600; }

  .details-columns { display: grid; grid-template-columns: 1.25fr 1fr; gap: 12px; }
  .details-panel {
    border-radius: var(--r-md); padding: 13px; display: flex; flex-direction: column; gap: 9px;
    background: var(--glass-card); border: 1px solid var(--border-glass);
  }
  .details-panel h4 { font-size: 13px; font-weight: 600; color: var(--text-strong); display: flex; justify-content: space-between; align-items: center; }
  .kv-row {
    display: flex; justify-content: space-between; align-items: center; gap: 10px;
    padding: 5px 0; border-bottom: 1px solid var(--border-glass); font-size: 12px;
  }
  .kv-row:last-child { border-bottom: none; }
  .kv-k { color: var(--dim); }
  .kv-v { color: var(--text-strong); font-weight: 500; text-align: right; word-break: break-all; }
  .notes-box {
    width: 100%; min-height: 92px; resize: vertical;
    background: var(--input-bg); color: var(--text-strong);
    border: 1px solid var(--border-glass); border-radius: var(--r-md);
    padding: 8px 10px; font-size: 12.5px; font-family: inherit; user-select: text;
  }
  .notes-box:focus { outline: none; border-color: var(--accent); }
  .ach-row {
    display: flex; align-items: center; gap: 9px; padding: 7px 9px; border-radius: var(--r-sm);
    background: var(--input-bg); border: 1px solid var(--border-glass);
  }
  .ach-check {
    width: 16px; height: 16px; border-radius: var(--r-sm); border: 1.5px solid var(--border-highlight);
    background: transparent; cursor: pointer; display: grid; place-items: center; flex-shrink: 0; color: #fff; font-size: 10px;
  }
  .ach-check.done { background: var(--green); border-color: var(--green); }

  /* FAB REMOVED IN FAVOR OF DESKTOP TOOLBAR */
  .fab-add { display: none; }

  /* RIGHT ACTIVITY & TRACKER INSPECTOR */
  .right-panel {
    background: var(--glass-sidebar);
    border-left: 1px solid var(--border-glass);
    padding: 13px 15px; display: flex; flex-direction: column; gap: 11px;
    height: 100vh; overflow: hidden;
  }
  .now-card {
    position: relative; border-radius: var(--r-md); padding: 11px 12px; overflow: hidden;
    background: var(--glass-card); border: 1px solid var(--border-glass);
    flex-shrink: 0; transition: border-color 0.2s;
  }
  .now-card.is-live { border-color: rgba(34, 197, 94, 0.45); }
  .now-card.is-paused { border-color: rgba(234, 179, 8, 0.45); }
  .now-bg { display: none; }
  .now-content { position: relative; z-index: 2; display: flex; flex-direction: column; gap: 8px; }
  .status-pill {
    display: inline-flex; align-items: center; gap: 5px; font-size: 11px; font-weight: 600;
    padding: 2px 7px; border-radius: var(--r-sm); width: fit-content;
    background: var(--pill-bg); border: 1px solid var(--border-glass); color: var(--muted);
    letter-spacing: 0.03em;
  }
  .status-pill.active { background: rgba(34,197,94,0.14); border-color: rgba(34,197,94,0.38); color: var(--green); }
  .status-pill.paused { background: rgba(234,179,8,0.14); border-color: rgba(234,179,8,0.38); color: var(--amber); }
  .dot { width: 5px; height: 5px; border-radius: 50%; background: currentColor; }
  .now-row { display: flex; align-items: center; gap: 9px; }
  .now-cover {
    width: 54px; height: 36px; border-radius: var(--r-sm); object-fit: cover; flex-shrink: 0;
    border: 1px solid var(--border-glass); background: var(--pill-bg);
    display: grid; place-items: center; font-weight: 700; font-size: 11px; color: var(--accent);
  }
  .now-title { font-size: 13.5px; font-weight: 600; color: var(--text-strong); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .now-sub { font-size: 11.5px; color: var(--muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .timer-row { display: flex; justify-content: space-between; align-items: center; gap: 8px; padding-top: 7px; border-top: 1px solid var(--border-glass); }
  .timer {
    font-family: "Cascadia Mono", "Consolas", ui-monospace, monospace;
    font-variant-numeric: tabular-nums; font-size: 19px; font-weight: 600; color: var(--text-strong); letter-spacing: -0.02em;
  }

  .stats-trio {
    display: grid; grid-template-columns: repeat(3, 1fr); flex-shrink: 0;
    background: var(--glass-card); border: 1px solid var(--border-glass); border-radius: var(--r-md);
  }
  .kpi-mini { padding: 8px 10px; border-right: 1px solid var(--border-glass); min-width: 0; }
  .kpi-mini:last-child { border-right: none; }
  .kpi-label { font-size: 11px; color: var(--dim); font-weight: 500; }
  .kpi-val { font-size: 13.5px; font-weight: 600; color: var(--text-strong); margin-top: 2px; font-variant-numeric: tabular-nums; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

  .most-played-card {
    display: flex; align-items: center; gap: 9px; padding: 8px 10px; border-radius: var(--r-md);
    background: var(--glass-card); border: 1px solid var(--border-glass);
    cursor: pointer; transition: background 0.12s, border-color 0.12s; flex-shrink: 0;
  }
  .most-played-card:hover { background: var(--glass-card-hover); border-color: var(--border-highlight); }
  .mp-cover {
    width: 44px; height: 28px; border-radius: var(--r-sm); object-fit: cover; flex-shrink: 0;
    background: var(--pill-bg); display: grid; place-items: center; font-weight: 700; font-size: 11px; color: var(--accent);
  }

  .panel-section-head {
    display: flex; justify-content: space-between; align-items: center;
    font-size: 11px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.05em; color: var(--dim);
    flex-shrink: 0; padding-top: 2px;
  }
  .chart-box {
    display: flex; align-items: flex-end; justify-content: space-between; gap: 5px;
    height: 60px; padding: 4px 2px 6px; border-bottom: 1px solid var(--border-glass); flex-shrink: 0;
  }
  .chart-col { flex: 1; display: flex; flex-direction: column; align-items: center; gap: 3px; height: 100%; justify-content: flex-end; }
  .chart-bar {
    width: 100%; max-width: 16px;
    background: var(--accent);
    border-radius: 2px 2px 0 0; min-height: 3px; opacity: 0.78;
    transition: opacity 0.12s;
  }
  .chart-col:hover .chart-bar { opacity: 1; }
  .chart-day { font-size: 11px; color: var(--dim); }

  .scroll-area { flex: 1; overflow-y: auto; padding-right: 2px; display: flex; flex-direction: column; gap: 1px; min-height: 0; }
  .session-row {
    display: flex; justify-content: space-between; align-items: center; gap: 8px;
    padding: 7px 6px; border-radius: var(--r-sm); cursor: pointer;
    background: transparent; border-bottom: 1px solid var(--border-glass); font-size: 12.5px; transition: background 0.12s;
  }
  .session-row:last-child { border-bottom: none; }
  .session-row:hover { background: var(--nav-hover); }
  .session-badge {
    font-family: "Cascadia Mono", ui-monospace, monospace; font-weight: 600; font-size: 11px; color: var(--green);
    padding: 2px 6px; border-radius: var(--r-sm); flex-shrink: 0;
    background: rgba(34,197,94,0.1);
  }

  /* TOAST, TIMELINE, PERF WIDGET & MODALS */
  .toast {
    position: fixed; bottom: 16px; left: 50%; transform: translateX(-50%);
    background: var(--toast-bg);
    border: 1px solid var(--border-highlight);
    color: var(--text-strong); padding: 7px 13px; border-radius: var(--r-md); font-size: 12px; font-weight: 500;
    box-shadow: var(--surface-shadow); opacity: 0; pointer-events: none; transition: opacity 0.16s; z-index: 90;
    display: inline-flex; align-items: center; gap: 9px;
  }
  .toast.show { opacity: 1; }
  .toast.has-undo.show { pointer-events: auto; }
  .toast-undo {
    padding: 2px 8px; border-radius: var(--r-sm); border: 1px solid var(--accent);
    background: var(--nav-active); color: var(--text-strong); font-size: 11px; font-weight: 600;
    cursor: pointer; font-family: inherit;
  }
  .toast-undo:hover { background: var(--accent); color: #fff; }

  .timeline-page {
    flex: 1; display: none; flex-direction: column; gap: 12px; min-height: 0; overflow-y: auto; padding-right: 4px;
  }
  .timeline-page.open { display: flex; }
  .timeline-tabs { display: flex; gap: 4px; flex-wrap: wrap; }
  .tl-cols { display: grid; grid-template-columns: 1fr 1.15fr; gap: 12px; }
  @media (max-width: 980px) { .tl-cols { grid-template-columns: 1fr; } }
  .tl-game-row {
    display: flex; flex-direction: column; gap: 5px; padding: 8px 10px; border-radius: var(--r-sm);
    background: var(--input-bg); border: 1px solid var(--border-glass); cursor: pointer; transition: border-color 0.12s;
  }
  .tl-game-row:hover { border-color: var(--border-highlight); background: var(--glass-card-hover); }
  .tl-track { height: 4px; border-radius: 2px; background: var(--pill-bg); overflow: hidden; }
  .tl-fill { height: 100%; border-radius: 2px; background: var(--accent); }

  .perf-widget {
    border-radius: var(--r-md); padding: 8px 9px; background: var(--glass-card);
    border: 1px solid var(--border-glass); display: none; flex-direction: column; gap: 6px; flex-shrink: 0;
  }
  .perf-widget.open { display: flex; }
  .perf-grid {
    display: grid; grid-template-columns: repeat(3, 1fr);
    border-top: 1px solid var(--border-glass); padding-top: 6px;
  }
  .perf-cell {
    padding: 2px 4px; text-align: center; border-right: 1px solid var(--border-glass);
  }
  .perf-cell:last-child { border-right: none; }
  .perf-k { font-size: 11px; color: var(--dim); text-transform: uppercase; font-weight: 600; }
  .perf-v { font-size: 12.5px; font-weight: 600; color: var(--text-strong); margin-top: 2px; font-variant-numeric: tabular-nums; }

  .note-tabs { display: flex; gap: 4px; flex-wrap: wrap; margin-bottom: 4px; }
  .note-tab-btn {
    padding: 4px 10px; border-radius: var(--r-sm); font-size: 11.5px; font-weight: 600; cursor: pointer;
    background: transparent; border: 1px solid var(--border-glass); color: var(--muted); font-family: inherit;
  }
  .note-tab-btn:hover { background: var(--nav-hover); color: var(--text-strong); }
  .note-tab-btn.active { background: var(--nav-active); border-color: var(--accent); color: var(--text-strong); }
  .mod-row {
    display: flex; align-items: center; justify-content: space-between; gap: 8px;
    padding: 6px 9px; border-radius: var(--r-sm); background: var(--input-bg); border: 1px solid var(--border-glass);
  }
  .warn-chip {
    font-size: 11px; padding: 2px 8px; border-radius: var(--r-sm); cursor: pointer; font-weight: 600;
    background: rgba(239,68,68,0.14); border: 1px solid rgba(239,68,68,0.4); color: var(--red);
  }

  .modal-backdrop {
    position: fixed; inset: 0; background: var(--modal-backdrop);
    display: none; place-items: center; z-index: 60; padding: 20px;
  }
  .modal {
    background: var(--modal-bg);
    border: 1px solid var(--border-highlight);
    box-shadow: 0 14px 36px rgba(0, 0, 0, 0.42);
    border-radius: var(--r-lg);
    padding: 18px 20px; width: 100%; max-width: 470px; max-height: 86vh; overflow-y: auto;
    display: flex; flex-direction: column; gap: 10px; color: var(--text);
  }
  .modal h3 { color: var(--text-strong); font-size: 15px; font-weight: 600; letter-spacing: -0.01em; }
  .field-label { font-size: 11px; color: var(--muted); font-weight: 600; margin-bottom: -4px; }
  .input-row { display: flex; gap: 7px; }
  .modal input {
    width: 100%; background: var(--input-bg); color: var(--text-strong);
    border: 1px solid var(--border-glass);
    padding: 6px 10px; border-radius: var(--r-md); font-size: 12.5px; user-select: text; font-family: inherit;
  }
  .modal input:focus { outline: none; border-color: var(--accent); }
  .chip-grid { display: flex; flex-wrap: wrap; gap: 5px; }
  .col-chip {
    padding: 4px 9px; border-radius: var(--r-sm); font-size: 11.5px; cursor: pointer;
    background: var(--input-bg); border: 1px solid var(--border-glass); color: var(--muted);
  }
  .col-chip.selected { background: var(--accent); border-color: var(--accent); color: #fff; font-weight: 600; }
  .scan-item {
    background: var(--input-bg); border: 1px solid var(--border-glass);
    border-radius: var(--r-md); padding: 9px 11px; display: flex; flex-direction: column; gap: 6px;
  }
  .media-preview {
    width: 46px; height: 30px; border-radius: var(--r-sm); object-fit: cover;
    border: 1px solid var(--border-glass); background: var(--input-bg); flex-shrink: 0;
  }
  .media-preview.icon-prev { width: 30px; height: 30px; }
  .modal-two-col { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }

  .settings-tabs { display: flex; gap: 5px; flex-wrap: wrap; border-bottom: 1px solid var(--border-glass); padding-bottom: 8px; }
  .settings-tab {
    padding: 5px 10px; border-radius: var(--r-sm); font-size: 12px; font-weight: 600; cursor: pointer;
    background: transparent; border: 1px solid transparent; color: var(--muted); font-family: inherit;
  }
  .settings-tab.active { background: var(--nav-active); border-color: var(--accent); color: var(--text-strong); }
  .settings-pane { display: none; flex-direction: column; gap: 0; }
  .settings-pane.active { display: flex; }
  .setting-row {
    display: flex; justify-content: space-between; align-items: center; gap: 14px;
    padding: 12px 2px; border-bottom: 1px solid var(--border-glass);
    background: transparent; border-radius: 0;
  }
  .setting-row:last-child { border-bottom: none; }
  .setting-info strong { font-size: 13px; font-weight: 600; color: var(--text-strong); display: block; }
  .setting-info span { font-size: 12px; color: var(--muted); line-height: 1.4; }
  .swatch-row { display: flex; gap: 6px; align-items: center; flex-wrap: wrap; }
  .swatch-btn {
    width: 18px; height: 18px; border-radius: var(--r-sm); border: 1px solid var(--border-highlight); cursor: pointer;
  }

  /* =========================================================
   * STYLE OPTION: FROSTED GLASS (ORIGINAL AESTHETIC)
   * ========================================================= */
  body[data-ui="glass"] {
    --r-sm: 8px;
    --r-md: 11px;
    --r-lg: 16px;
    --bg-base: #0d0c16;
    --bg-radial: #1b1830;
    --orb-1: #5b4df5;
    --orb-2: #0ea5e9;
    --orb-3: #8b5cf6;
    --glass-sidebar: rgba(20, 19, 32, 0.72);
    --glass-panel: rgba(26, 25, 42, 0.56);
    --glass-card: rgba(255, 255, 255, 0.05);
    --glass-card-hover: rgba(255, 255, 255, 0.095);
    --border-glass: rgba(255, 255, 255, 0.09);
    --border-highlight: rgba(255, 255, 255, 0.2);
    --surface-shadow: 0 18px 42px rgba(0, 0, 0, 0.38), inset 0 1px 0 rgba(255, 255, 255, 0.1);
    --text: #f1f5f9;
    --text-strong: #ffffff;
    --muted: #a1a1b5;
    --dim: #71718a;
    --accent: #7c6cf6;
    --accent-2: #a855f7;
    --green: #34d399;
    --amber: #fbbf24;
    --red: #f87171;
    --input-bg: rgba(255, 255, 255, 0.06);
    --select-opt-bg: #171626;
    --modal-bg: rgba(22, 21, 36, 0.86);
    --modal-backdrop: rgba(6, 5, 14, 0.65);
    --toast-bg: rgba(22, 21, 36, 0.92);
    --pill-bg: rgba(255, 255, 255, 0.08);
    --nav-hover: rgba(255, 255, 255, 0.06);
    --nav-active: rgba(255, 255, 255, 0.09);
    --scroll-thumb: rgba(255, 255, 255, 0.16);
  }
  body[data-ui="glass"][data-theme="iphone"] {
    --bg-base: #e7ebf2; --bg-radial: #f6f8fc;
    --orb-1: #9fb3ee; --orb-2: #8bc6e5; --orb-3: #d6aed5;
    --glass-sidebar: rgba(244, 246, 250, 0.78); --glass-panel: rgba(248, 250, 253, 0.68);
    --glass-card: rgba(255, 255, 255, 0.78); --glass-card-hover: rgba(255, 255, 255, 0.94);
    --border-glass: rgba(15, 23, 42, 0.09); --border-highlight: rgba(15, 23, 42, 0.18);
    --surface-shadow: 0 12px 28px rgba(15, 23, 42, 0.08), inset 0 1px 0 rgba(255, 255, 255, 0.85);
    --text: #1e293b; --text-strong: #0f172a; --muted: #475569; --dim: #64748b;
    --accent: #007aff; --accent-2: #5856d6;
    --green: #059669; --amber: #d97706; --red: #dc2626;
    --input-bg: rgba(255, 255, 255, 0.84); --select-opt-bg: #ffffff;
    --modal-bg: rgba(248, 250, 253, 0.94); --modal-backdrop: rgba(15, 23, 42, 0.3);
    --toast-bg: rgba(255, 255, 255, 0.96); --pill-bg: rgba(15, 23, 42, 0.06);
    --nav-hover: rgba(15, 23, 42, 0.05); --nav-active: rgba(0, 122, 255, 0.12);
    --scroll-thumb: rgba(15, 23, 42, 0.18);
  }
  body[data-ui="glass"][data-theme="dimlight"] {
    --bg-base: #b8c2d2; --bg-radial: #ced6e4;
    --orb-1: #8499d9; --orb-2: #6fa9c9; --orb-3: #b389b2;
    --glass-sidebar: rgba(202, 210, 224, 0.76); --glass-panel: rgba(208, 215, 229, 0.66);
    --glass-card: rgba(224, 230, 240, 0.7); --glass-card-hover: rgba(235, 240, 248, 0.88);
    --border-glass: rgba(15, 23, 42, 0.11); --border-highlight: rgba(15, 23, 42, 0.22);
    --surface-shadow: 0 14px 34px rgba(15, 23, 42, 0.1), inset 0 1px 0 rgba(255, 255, 255, 0.65);
    --text: #1e293b; --text-strong: #0f172a; --muted: #475569; --dim: #5b6b82;
    --accent: #007aff; --accent-2: #5856d6;
    --green: #059669; --amber: #d97706; --red: #dc2626;
    --input-bg: rgba(228, 234, 244, 0.78); --select-opt-bg: #dbe2ee;
    --modal-bg: rgba(214, 221, 234, 0.92); --modal-backdrop: rgba(15, 23, 42, 0.36);
    --toast-bg: rgba(214, 221, 234, 0.96); --pill-bg: rgba(15, 23, 42, 0.08);
    --nav-hover: rgba(15, 23, 42, 0.06); --nav-active: rgba(0, 122, 255, 0.14);
    --scroll-thumb: rgba(15, 23, 42, 0.2);
  }
  body[data-ui="glass"][data-theme="dark"] {
    --bg-base: #06070a; --bg-radial: #11131a;
    --orb-1: #272a36; --orb-2: #1b2130; --orb-3: #292436;
    --glass-sidebar: rgba(14, 15, 20, 0.8); --glass-panel: rgba(18, 20, 26, 0.68);
    --glass-card: rgba(255, 255, 255, 0.04); --glass-card-hover: rgba(255, 255, 255, 0.085);
    --border-glass: rgba(255, 255, 255, 0.08); --border-highlight: rgba(255, 255, 255, 0.18);
    --accent: #3b82f6; --accent-2: #60a5fa;
    --input-bg: rgba(255, 255, 255, 0.055); --select-opt-bg: #11131a;
    --modal-bg: rgba(16, 18, 24, 0.9); --toast-bg: rgba(16, 18, 24, 0.94);
  }
  body[data-ui="glass"][data-theme="cyberpunk"] {
    --bg-base: #090512; --bg-radial: #230c33;
    --orb-1: #ec4899; --orb-2: #06b6d4; --orb-3: #8b5cf6;
    --accent: #f472b6; --accent-2: #22d3ee;
  }
  body[data-ui="glass"][data-theme="emerald"] {
    --bg-base: #040d0a; --bg-radial: #0b2920;
    --orb-1: #10b981; --orb-2: #0d9488; --orb-3: #3b82f6;
    --accent: #34d399; --accent-2: #2dd4bf;
  }
  body[data-ui="glass"][data-theme="amber"] {
    --bg-base: #0e0804; --bg-radial: #291608;
    --orb-1: #f59e0b; --orb-2: #ea580c; --orb-3: #e11d48;
    --accent: #fbbf24; --accent-2: #fb7185;
  }
  body[data-ui="glass"][data-theme="transparent"] {
    --bg-base: transparent; --bg-radial: transparent;
    --glass-sidebar: rgba(14, 18, 30, 0.28); --glass-panel: rgba(12, 16, 28, 0.16);
    --glass-card: rgba(255, 255, 255, 0.08); --glass-card-hover: rgba(255, 255, 255, 0.17);
    --border-glass: rgba(255, 255, 255, 0.22); --border-highlight: rgba(255, 255, 255, 0.42);
    --accent: #38bdf8; --accent-2: #818cf8;
  }
  body[data-ui="glass"] .ambient-canvas {
    background: radial-gradient(circle at 18% 12%, var(--bg-radial) 0%, var(--bg-base) 74%);
  }
  body[data-ui="glass"] .orb {
    display: block; position: absolute; border-radius: 50%; opacity: 0.28; pointer-events: none;
  }
  body[data-ui="glass"] .orb-1 { width: 640px; height: 640px; background: radial-gradient(circle, var(--orb-1) 0%, transparent 68%); top: -220px; left: -160px; }
  body[data-ui="glass"] .orb-2 { width: 580px; height: 580px; background: radial-gradient(circle, var(--orb-2) 0%, transparent 68%); bottom: -210px; right: 12%; }
  body[data-ui="glass"] .orb-3 { width: 500px; height: 500px; background: radial-gradient(circle, var(--orb-3) 0%, transparent 68%); top: 24%; right: -150px; }
  body[data-ui="glass"] .app-shell { grid-template-columns: 214px 1fr 314px; }
  body[data-ui="glass"] .sidebar,
  body[data-ui="glass"] .right-panel {
    backdrop-filter: blur(14px) saturate(145%);
    padding: 18px 14px 16px;
  }
  body[data-ui="glass"] .brand { border-bottom: none; padding-bottom: 14px; }
  body[data-ui="glass"] .brand img { width: 28px !important; height: 28px !important; border-radius: 8px !important; }
  body[data-ui="glass"] .nav-btn { padding: 8px 11px; border-radius: 10px; font-size: 13px; }
  body[data-ui="glass"] .nav-btn:hover { transform: translateX(5px); border-color: var(--border-glass); box-shadow: 0 6px 16px rgba(0,0,0,0.14); }
  body[data-ui="glass"] .nav-btn.active::before { left: -14px; width: 3px; border-radius: 0 4px 4px 0; }
  body[data-ui="glass"] .theme-dot { width: 18px; height: 18px; border-radius: 50%; border-width: 2px; }
  body[data-ui="glass"] .theme-dot.active { outline: none; transform: scale(1.16); border-color: var(--accent); box-shadow: 0 0 10px var(--accent); }
  body[data-ui="glass"] .btn { border-radius: 10px; }
  body[data-ui="glass"] .btn.primary { background: linear-gradient(135deg, var(--accent), var(--accent-2)); border-color: rgba(255,255,255,0.22); }
  body[data-ui="glass"] .btn.play { background: linear-gradient(135deg, rgba(16,185,129,0.94), rgba(5,150,105,0.94)); border-color: rgba(255,255,255,0.28); }
  body[data-ui="glass"] .top-toolbar { border-bottom: none; padding-bottom: 4px; }
  body[data-ui="glass"] .search-pill-wrap { border-radius: 12px; height: 34px; }
  body[data-ui="glass"] .tool-square-btn { width: 34px; height: 34px; border-radius: 10px; background: var(--input-bg); }
  body[data-ui="glass"] .tool-square-btn:hover { transform: translateY(-1px); border-color: var(--accent); }
  body[data-ui="glass"] .tool-popover,
  body[data-ui="glass"] .ctx-menu,
  body[data-ui="glass"] .modal,
  body[data-ui="glass"] .bulk-bar { backdrop-filter: blur(28px) saturate(185%); border-radius: 16px; }
  body[data-ui="glass"] .game-grid.size-1 { grid-template-columns: minmax(320px, 560px); justify-content: center; }
  body[data-ui="glass"] .game-card { border-radius: 16px; box-shadow: var(--surface-shadow); }
  body[data-ui="glass"] .game-card:hover { transform: translateY(-4px) scale(1.012); border-color: var(--accent); box-shadow: 0 18px 38px rgba(0,0,0,0.44), 0 0 0 1px var(--accent); }
  body[data-ui="glass"] .status-badge,
  body[data-ui="glass"] .fav-btn,
  body[data-ui="glass"] .toast,
  body[data-ui="glass"] .filter-chip { border-radius: 999px; }
  body[data-ui="glass"] .fab-add {
    display: grid; position: absolute; right: 22px; bottom: 20px; z-index: 20;
    width: 44px; height: 44px; border-radius: 50%;
    background: linear-gradient(135deg, var(--accent), var(--accent-2));
    border: 1px solid rgba(255,255,255,0.35); color: #fff; font-size: 22px;
    place-items: center; cursor: pointer; box-shadow: 0 10px 26px rgba(0,0,0,0.32);
  }
  body[data-ui="glass"] .now-card,
  body[data-ui="glass"] .most-played-card,
  body[data-ui="glass"] .perf-widget,
  body[data-ui="glass"] .details-panel { border-radius: 14px; box-shadow: var(--surface-shadow); }
  body[data-ui="glass"] .now-bg { display: block; position: absolute; inset: 0; background-size: cover; background-position: center; opacity: 0.22; filter: blur(18px); transform: scale(1.2); pointer-events: none; }
  body[data-ui="glass"] .stats-trio,
  body[data-ui="glass"] .details-stats-bar,
  body[data-ui="glass"] .perf-grid { background: transparent; border: none; gap: 7px; padding-top: 0; }
  body[data-ui="glass"] .kpi-mini,
  body[data-ui="glass"] .d-stat-box,
  body[data-ui="glass"] .perf-cell { background: var(--glass-card); border: 1px solid var(--border-glass); border-radius: 11px; }
  body[data-ui="glass"] .chart-bar,
  body[data-ui="glass"] .tl-fill { background: linear-gradient(180deg, var(--accent), var(--accent-2)); border-radius: 5px; }
  body[data-ui="glass"] .session-row { background: var(--glass-card); border: 1px solid var(--border-glass); border-radius: 10px; padding: 7px 9px; margin-bottom: 4px; }
  body[data-ui="glass"] .settings-shell { border: none; background: transparent; gap: 14px; }
  body[data-ui="glass"] .settings-nav { border: 1px solid var(--border-glass); border-radius: 14px; background: var(--glass-card); }
  body[data-ui="glass"] .settings-body { border: 1px solid var(--border-glass); border-radius: 14px; background: var(--glass-card); gap: 10px; padding: 14px 16px; }
  body[data-ui="glass"] .setting-row { background: var(--glass-card); border: 1px solid var(--border-glass); border-radius: 12px; padding: 10px 12px; }
  body[data-ui="glass"] .details-hero { border-radius: 18px; min-height: 260px; box-shadow: var(--surface-shadow); }
  body[data-ui="glass"] .details-title { font-size: 24px; }
  body[data-ui="glass"].perf-saver .orb { display: none; }

  /* IGDB Metadata Search, SteamGridDB Artwork Picker & Enriched Details */
  .status-chip {
    display: inline-flex; align-items: center; gap: 5px;
    padding: 2px 8px; border-radius: var(--r-sm); font-size: 11px; font-weight: 600;
    border: 1px solid var(--border-glass); background: var(--pill-bg); color: var(--muted);
  }
  .status-chip.ok { color: var(--green); border-color: rgba(34,197,94,0.35); background: rgba(34,197,94,0.1); }
  .status-chip.warn { color: var(--amber); border-color: rgba(245,158,11,0.35); background: rgba(245,158,11,0.1); }
  .status-chip.err { color: var(--red); border-color: rgba(239,68,68,0.35); background: rgba(239,68,68,0.1); }

  .meta-search-shell {
    display: grid; grid-template-columns: 270px 1fr; gap: 12px; min-height: 360px; max-height: 64vh;
  }
  .meta-res-list {
    display: flex; flex-direction: column; gap: 4px; overflow-y: auto; padding-right: 4px;
    border-right: 1px solid var(--border-glass);
  }
  .meta-res-item {
    display: flex; gap: 9px; align-items: center; padding: 7px 8px; border-radius: var(--r-md);
    border: 1px solid transparent; cursor: pointer; background: transparent; text-align: left;
    color: var(--text); transition: background 0.12s, border-color 0.12s;
  }
  .meta-res-item:hover { background: var(--nav-hover); border-color: var(--border-glass); }
  .meta-res-item.active { background: var(--accent-soft); border-color: var(--accent); }
  .meta-res-thumb {
    width: 38px; height: 50px; border-radius: var(--r-sm); object-fit: cover;
    background: var(--pill-bg); flex-shrink: 0; border: 1px solid var(--border-glass);
  }
  .meta-preview-pane {
    overflow-y: auto; padding-right: 4px; display: flex; flex-direction: column; gap: 10px;
  }
  .meta-preview-head { display: flex; gap: 12px; align-items: flex-start; }
  .meta-preview-cover {
    width: 96px; height: 128px; border-radius: var(--r-md); object-fit: cover;
    border: 1px solid var(--border-glass); background: var(--pill-bg); flex-shrink: 0;
  }
  .meta-kv-grid {
    display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 6px 12px;
    padding: 9px 10px; border-radius: var(--r-md); background: var(--pill-bg); border: 1px solid var(--border-glass);
  }
  .meta-kv-item { min-width: 0; }
  .meta-kv-lbl { font-size: 10.5px; text-transform: uppercase; letter-spacing: 0.04em; color: var(--dim); font-weight: 600; }
  .meta-kv-val { font-size: 12.5px; color: var(--text-strong); margin-top: 1px; word-break: break-word; }

  .art-tabs { display: flex; gap: 4px; flex-wrap: wrap; border-bottom: 1px solid var(--border-glass); padding-bottom: 8px; }
  .art-tab-btn {
    padding: 5px 10px; border-radius: var(--r-sm); border: 1px solid var(--border-glass);
    background: transparent; color: var(--muted); font-size: 12px; font-weight: 600; cursor: pointer;
  }
  .art-tab-btn:hover { background: var(--nav-hover); color: var(--text-strong); }
  .art-tab-btn.active { background: var(--accent-soft); border-color: var(--accent); color: var(--text-strong); }
  .art-grid {
    display: grid; grid-template-columns: repeat(auto-fill, minmax(168px, 1fr)); gap: 10px;
    overflow-y: auto; max-height: 48vh; padding-right: 4px;
  }
  .art-tile {
    display: flex; flex-direction: column; gap: 5px; padding: 6px; border-radius: var(--r-md);
    border: 1px solid var(--border-glass); background: var(--pill-bg); cursor: pointer;
    transition: border-color 0.12s, background 0.12s; text-align: left;
  }
  .art-tile:hover { border-color: var(--accent); background: var(--nav-hover); }
  .art-tile.active { border-color: var(--accent); box-shadow: 0 0 0 1px var(--accent); background: var(--accent-soft); }
  .art-thumb {
    width: 100%; height: 102px; object-fit: contain; border-radius: var(--r-sm);
    background: rgba(0,0,0,0.22);
  }
  .art-thumb.portrait { height: 146px; }
  .art-meta-line { font-size: 10.5px; color: var(--muted); display: flex; justify-content: space-between; gap: 4px; }

  .screenshot-strip {
    display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 8px;
  }
  .screenshot-thumb {
    width: 100%; aspect-ratio: 16 / 9; object-fit: cover; border-radius: var(--r-sm);
    border: 1px solid var(--border-glass); cursor: pointer; transition: opacity 0.12s, border-color 0.12s;
  }
  .screenshot-thumb:hover { opacity: 0.92; border-color: var(--accent); }
  .meta-link-pill {
    display: inline-flex; align-items: center; gap: 4px; padding: 3px 9px; border-radius: var(--r-sm);
    border: 1px solid var(--border-glass); background: var(--pill-bg); color: var(--text);
    font-size: 11.5px; cursor: pointer; text-decoration: none;
  }
  .meta-link-pill:hover { border-color: var(--accent); color: var(--text-strong); }
  .cred-drawer {
    display: none; flex-direction: column; gap: 8px; padding: 10px 12px;
    border-radius: var(--r-md); border: 1px solid var(--border-glass); background: var(--pill-bg);
  }

  /* COMPREHENSIVE STATISTICS PAGE */
  .stats-page {
    flex: 1; display: none; flex-direction: column; gap: 12px; min-height: 0; overflow-y: auto; padding-right: 4px;
  }
  .stats-page.open { display: flex; }
  .stats-header {
    display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 10px;
    padding-bottom: 10px; border-bottom: 1px solid var(--border-glass);
  }
  .stats-subnav {
    display: flex; gap: 4px; flex-wrap: wrap; border-bottom: 1px solid var(--border-glass); padding-bottom: 8px;
  }
  .stats-sub-btn {
    padding: 5px 11px; border-radius: var(--r-sm); font-size: 12px; font-weight: 600; cursor: pointer;
    background: transparent; border: 1px solid transparent; color: var(--muted); font-family: inherit;
    transition: background 0.12s, color 0.12s, border-color 0.12s;
  }
  .stats-sub-btn:hover { background: var(--nav-hover); color: var(--text-strong); }
  .stats-sub-btn.active { background: var(--nav-active); border-color: var(--accent); color: var(--text-strong); }

  .stats-range-bar { display: flex; gap: 4px; flex-wrap: wrap; align-items: center; }
  .range-pill {
    padding: 4px 9px; border-radius: var(--r-sm); font-size: 11.5px; font-weight: 600; cursor: pointer;
    background: var(--input-bg); border: 1px solid var(--border-glass); color: var(--muted); font-family: inherit;
  }
  .range-pill:hover { border-color: var(--border-highlight); color: var(--text-strong); }
  .range-pill.active { background: var(--accent-soft); border-color: var(--accent); color: var(--text-strong); }
  .range-date-inp {
    background: var(--input-bg); color: var(--text-strong); border: 1px solid var(--border-glass);
    border-radius: var(--r-sm); padding: 3px 7px; font-size: 11.5px; font-family: inherit;
  }
  .stats-scope-note {
    display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap;
    font-size: 11.5px; color: var(--muted);
  }

  .stats-kpi-grid { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 8px; }
  @media (max-width: 980px) { .stats-kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
  .stats-kpi {
    background: var(--glass-card); border: 1px solid var(--border-glass); border-radius: var(--r-md);
    padding: 10px 12px; display: flex; flex-direction: column; gap: 3px; min-width: 0;
  }
  .stats-kpi.clickable { cursor: pointer; }
  .stats-kpi.clickable:hover { border-color: var(--border-highlight); background: var(--glass-card-hover); }
  .stats-kpi-lbl { font-size: 11px; color: var(--dim); text-transform: uppercase; letter-spacing: 0.04em; font-weight: 600; }
  .stats-kpi-val { font-size: 18px; font-weight: 700; color: var(--text-strong); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; font-variant-numeric: tabular-nums; }
  .stats-kpi-sub { font-size: 11px; color: var(--muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

  .stats-panel {
    background: var(--glass-card); border: 1px solid var(--border-glass); border-radius: var(--r-md);
    padding: 12px 14px; display: flex; flex-direction: column; gap: 10px; min-width: 0;
  }
  .stats-panel-head {
    display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap;
  }
  .stats-panel-title { font-size: 12.5px; font-weight: 600; color: var(--text-strong); letter-spacing: -0.01em; }
  .stats-grid-2 { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }
  .stats-grid-3 { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 10px; }
  @media (max-width: 1060px) { .stats-grid-2, .stats-grid-3 { grid-template-columns: 1fr; } }

  .act-chart {
    display: flex; align-items: flex-end; gap: 3px; height: 138px;
    padding: 10px 4px 2px; border-bottom: 1px solid var(--border-glass);
  }
  .act-col {
    flex: 1; min-width: 4px; height: 100%; display: flex; flex-direction: column; justify-content: flex-end; align-items: center;
    cursor: pointer; position: relative;
  }
  .act-bar {
    width: 100%; max-width: 24px; background: var(--accent); border-radius: 2px 2px 0 0; opacity: 0.85;
    transition: opacity 0.1s;
  }
  .act-col:hover .act-bar { opacity: 1; }
  .act-labels {
    display: flex; justify-content: space-between; gap: 6px; font-size: 10.5px; color: var(--dim); padding-top: 4px;
    font-variant-numeric: tabular-nums;
  }

  .hm-outer { display: flex; flex-direction: column; gap: 6px; overflow-x: auto; padding-bottom: 2px; }
  .hm-grid { display: flex; gap: 3px; align-items: flex-start; }
  .hm-week { display: flex; flex-direction: column; gap: 3px; }
  .hm-cell {
    width: 11px; height: 11px; border-radius: 2px; background: var(--input-bg);
    border: 1px solid var(--border-glass); cursor: default;
  }
  .hm-cell.lg { width: 13px; height: 13px; }
  .hm-cell.out { opacity: 0.25; }
  .hm-cell[data-lvl="1"] { background: rgba(94, 106, 210, 0.28); border-color: rgba(94, 106, 210, 0.45); }
  .hm-cell[data-lvl="2"] { background: rgba(94, 106, 210, 0.52); border-color: rgba(94, 106, 210, 0.68); }
  .hm-cell[data-lvl="3"] { background: rgba(94, 106, 210, 0.76); border-color: rgba(94, 106, 210, 0.88); }
  .hm-cell[data-lvl="4"] { background: var(--accent); border-color: var(--accent-2); }
  .hm-legend { display: flex; align-items: center; gap: 4px; font-size: 10.5px; color: var(--dim); }

  .tier-badge {
    display: inline-flex; align-items: center; gap: 4px; padding: 2px 7px; border-radius: var(--r-sm);
    font-size: 11px; font-weight: 600; border: 1px solid var(--border-glass); background: var(--pill-bg);
  }
  .tier-bronze { color: #d99b66; border-color: rgba(217,155,102,0.4); }
  .tier-silver { color: #cbd5e1; border-color: rgba(203,213,225,0.4); }
  .tier-gold { color: #fbbf24; border-color: rgba(251,191,36,0.45); }
  .tier-platinum { color: #67e8f9; border-color: rgba(103,232,249,0.45); }
  .tier-diamond { color: #a78bfa; border-color: rgba(167,139,250,0.5); }
  .tier-unranked { color: var(--dim); }

  .stat-bar-row { display: flex; align-items: center; gap: 8px; font-size: 12px; }
  .stat-bar-track { flex: 1; height: 6px; border-radius: 3px; background: var(--pill-bg); overflow: hidden; }
  .stat-bar-fill { height: 100%; background: var(--accent); border-radius: 3px; }

  .game-mini-row {
    display: flex; align-items: center; gap: 9px; padding: 6px 8px; border-radius: var(--r-sm);
    border: 1px solid var(--border-glass); background: var(--input-bg); cursor: pointer;
  }
  .game-mini-row:hover { border-color: var(--border-highlight); background: var(--glass-card-hover); }
  .game-mini-thumb {
    width: 36px; height: 24px; border-radius: 3px; object-fit: cover; background: var(--pill-bg); flex-shrink: 0;
  }
  .ms-card {
    display: flex; gap: 10px; align-items: flex-start; padding: 9px 11px; border-radius: var(--r-md);
    border: 1px solid var(--border-glass); background: var(--input-bg);
  }
  .ms-card.unlocked { border-color: rgba(94,106,210,0.45); }
  .ms-card.locked { opacity: 0.72; }
  .ms-ico {
    width: 30px; height: 30px; border-radius: var(--r-sm); display: grid; place-items: center;
    background: var(--pill-bg); border: 1px solid var(--border-glass); font-size: 14px; flex-shrink: 0;
  }
  .sess-row-detail {
    display: grid; grid-template-columns: minmax(160px, 1.4fr) 1fr 1fr 86px 78px; gap: 8px; align-items: center;
    padding: 7px 9px; border-radius: var(--r-sm); border-bottom: 1px solid var(--border-glass); cursor: pointer;
    font-size: 12px;
  }
  .sess-row-detail:hover { background: var(--nav-hover); }
  @media (max-width: 900px) { .sess-row-detail { grid-template-columns: 1fr auto; } }

  .wrapped-stage {
    border: 1px solid var(--border-glass); border-radius: var(--r-md); background: var(--glass-card);
    padding: 18px 20px; display: flex; flex-direction: column; gap: 14px; min-height: 290px;
  }
  .thresh-grid { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 6px; width: 100%; }
  .thresh-box { display: flex; flex-direction: column; gap: 3px; font-size: 11px; color: var(--muted); }
  .thresh-box input {
    background: var(--input-bg); color: var(--text-strong); border: 1px solid var(--border-glass);
    border-radius: var(--r-sm); padding: 4px 6px; font-size: 12px; width: 100%;
  }

  /* DEDICATED PERSONALIZED HOME PAGE */
  .home-page {
    flex: 1; display: none; flex-direction: column; gap: 14px; min-height: 0; overflow-y: auto; padding-right: 4px;
  }
  .home-page.open { display: flex; }
  .home-topbar {
    display: flex; justify-content: space-between; align-items: center; gap: 10px; flex-wrap: wrap;
  }
  .home-hero {
    position: relative; border-radius: var(--r-md); overflow: hidden;
    border: 1px solid var(--border-glass); background: var(--glass-card);
    min-height: 215px; display: flex; align-items: flex-end;
  }
  .home-hero-bg {
    position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; object-position: center 30%;
  }
  .home-hero-scrim {
    position: absolute; inset: 0;
    background: linear-gradient(90deg, rgba(10,12,18,0.94) 0%, rgba(10,12,18,0.78) 54%, rgba(10,12,18,0.38) 100%);
  }
  body[data-theme="iphone"] .home-hero-scrim,
  body[data-theme="dimlight"] .home-hero-scrim {
    background: linear-gradient(90deg, rgba(15,23,42,0.88) 0%, rgba(15,23,42,0.72) 55%, rgba(15,23,42,0.32) 100%);
  }
  .home-hero-inner {
    position: relative; z-index: 2; width: 100%; padding: 18px 20px;
    display: flex; justify-content: space-between; align-items: flex-end; gap: 18px; flex-wrap: wrap;
  }
  .home-hero-left { flex: 1; min-width: 260px; display: flex; flex-direction: column; gap: 8px; }
  .home-kicker {
    font-size: 11px; font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase; color: var(--accent-2);
  }
  .home-hero-logo { max-width: 260px; max-height: 56px; object-fit: contain; object-position: left center; }
  .home-hero-title { font-size: 24px; font-weight: 700; color: #f8fafc; letter-spacing: -0.02em; line-height: 1.15; margin: 0; }
  .home-hero-meta { display: flex; gap: 10px; align-items: center; flex-wrap: wrap; font-size: 12px; color: #cbd5e1; }
  .home-hero-actions { display: flex; gap: 7px; flex-wrap: wrap; align-items: center; margin-top: 2px; }
  .home-hero-right {
    display: flex; flex-direction: column; gap: 6px; align-items: flex-end; max-width: 380px;
  }
  .home-ql-strip { display: flex; gap: 6px; flex-wrap: wrap; justify-content: flex-end; }
  .home-ql-tile {
    width: 66px; height: 42px; border-radius: var(--r-sm); overflow: hidden; position: relative;
    border: 1px solid rgba(255,255,255,0.18); background: rgba(15,23,42,0.72); cursor: pointer;
    transition: border-color 0.12s, transform 0.12s; flex-shrink: 0;
  }
  .home-ql-tile:hover { border-color: var(--accent); transform: translateY(-1px); }
  .home-ql-tile img { width: 100%; height: 100%; object-fit: cover; display: block; }
  .home-ql-tile span {
    position: absolute; inset: 0; display: grid; place-items: center; font-size: 10px; font-weight: 700; color: #e2e8f0;
    background: rgba(15,23,42,0.55); opacity: 0; transition: opacity 0.12s; padding: 2px; text-align: center;
  }
  .home-ql-tile:hover span, .home-ql-tile.no-img span { opacity: 1; }

  .home-split-2 { display: grid; grid-template-columns: 1.15fr 1fr; gap: 12px; }
  @media (max-width: 1020px) { .home-split-2 { grid-template-columns: 1fr; } }
  .home-panel {
    background: var(--glass-card); border: 1px solid var(--border-glass); border-radius: var(--r-md);
    padding: 13px 15px; display: flex; flex-direction: column; gap: 10px; min-width: 0;
  }
  .home-panel-head {
    display: flex; justify-content: space-between; align-items: center; gap: 8px;
  }
  .home-panel-title { font-size: 13px; font-weight: 600; color: var(--text-strong); letter-spacing: -0.01em; }
  .home-dist-bar {
    height: 7px; border-radius: 4px; overflow: hidden; display: flex; background: var(--pill-bg); gap: 1px;
  }
  .home-launcher-legend { display: flex; gap: 10px; flex-wrap: wrap; font-size: 11.5px; color: var(--muted); }
  .home-l-dot { display: inline-block; width: 7px; height: 7px; border-radius: 2px; margin-right: 4px; vertical-align: middle; }

  .home-continue-grid {
    display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: 10px;
  }
  .home-cont-card {
    display: flex; gap: 10px; align-items: center; padding: 8px 10px; border-radius: var(--r-md);
    border: 1px solid var(--border-glass); background: var(--input-bg); cursor: pointer;
    transition: border-color 0.12s, background 0.12s;
  }
  .home-cont-card:hover { border-color: var(--border-highlight); background: var(--glass-card-hover); }
  .home-cont-art {
    width: 68px; height: 42px; border-radius: var(--r-sm); object-fit: cover; background: var(--pill-bg); flex-shrink: 0;
  }
  .home-pn-row {
    display: flex; align-items: center; gap: 9px; padding: 7px 9px; border-radius: var(--r-sm);
    border: 1px solid var(--border-glass); background: var(--input-bg);
  }
  .home-pn-row:hover { border-color: var(--border-highlight); }
  .home-reroll-card {
    display: flex; gap: 11px; align-items: center; padding: 9px 10px; border-radius: var(--r-md);
    border: 1px solid var(--border-glass); background: var(--input-bg);
  }
  .home-reroll-art {
    width: 56px; height: 74px; border-radius: var(--r-sm); object-fit: cover; background: var(--pill-bg); flex-shrink: 0;
  }

  /* ===== V2.6 EXPANSION: 12 INTEGRATED FEATURES ===== */
  .gp-focus {
    outline: 2px solid var(--accent) !important;
    outline-offset: 2px !important;
    box-shadow: 0 0 0 4px var(--accent-soft), 0 8px 20px rgba(0,0,0,0.35) !important;
  }
  .gp-banner {
    position: fixed; bottom: 14px; left: 50%; transform: translateX(-50%);
    z-index: 95; display: none; align-items: center; gap: 10px;
    padding: 6px 14px; border-radius: 999px;
    background: var(--modal-bg); border: 1px solid var(--border-strong);
    box-shadow: var(--shadow-lg); font-size: 11.5px; color: var(--muted);
    pointer-events: none;
  }
  body.gamepad-active .gp-banner { display: inline-flex; }

  .upd-badge {
    display: inline-flex; align-items: center; gap: 4px;
    padding: 2px 7px; border-radius: 999px; font-size: 10.5px; font-weight: 600;
    background: rgba(245, 158, 11, 0.16); color: #fbbf24;
    border: 1px solid rgba(245, 158, 11, 0.35);
  }
  .smart-col-badge {
    display: inline-flex; align-items: center; padding: 1px 5px; border-radius: 4px;
    font-size: 9.5px; font-weight: 700; letter-spacing: 0.04em; text-transform: uppercase;
    background: var(--accent-soft); color: var(--accent); border: 1px solid var(--accent-border);
    flex-shrink: 0;
  }
  .notif-badge {
    position: absolute; top: 2px; right: 2px; min-width: 14px; height: 14px;
    padding: 0 3px; border-radius: 999px; background: var(--red, #ef4444); color: #fff;
    font-size: 9.5px; font-weight: 700; line-height: 14px; text-align: center;
    display: none; pointer-events: none;
  }
  .notif-badge.show { display: inline-block; }

  /* Compact Mode */
  #compactHeaderBar {
    display: none; align-items: center; justify-content: space-between; gap: 8px;
    padding: 8px 10px; background: var(--glass-card); border: 1px solid var(--border-glass);
    border-radius: var(--r-md); margin-bottom: 8px;
  }
  #compactQuickTabs { display: none; gap: 6px; margin-bottom: 8px; flex-wrap: wrap; }
  body.compact-mode .sidebar,
  body.compact-mode .right-panel,
  body.compact-mode .fab-add,
  body.compact-mode .top-toolbar .toolbar-icon-group,
  body.compact-mode .lib-subheader,
  body.compact-mode #quickAddDrawer { display: none !important; }
  body.compact-mode .app-shell { grid-template-columns: 1fr !important; padding: 8px !important; gap: 0 !important; }
  body.compact-mode .center-pane { padding: 8px !important; border-radius: var(--r-md) !important; }
  body.compact-mode #compactHeaderBar { display: flex; }
  body.compact-mode #compactQuickTabs { display: flex; }
  body.compact-mode .top-toolbar { padding: 0; border: none; background: transparent; margin-bottom: 6px; }
  body.compact-mode .top-toolbar .toolbar-left { width: 100%; }
  body.compact-mode .top-toolbar .toolbar-left > button { display: none; }
  body.compact-mode .game-grid { grid-template-columns: repeat(auto-fill, minmax(112px, 1fr)) !important; gap: 8px !important; }

  /* Storage, History, Recommendations & Profile UI */
  .subview-tabs { display: inline-flex; gap: 4px; background: var(--pill-bg); padding: 3px; border-radius: var(--r-sm); border: 1px solid var(--border-glass); }
  .subview-tab {
    border: none; background: transparent; color: var(--muted); padding: 5px 12px;
    border-radius: 6px; font-size: 12px; font-weight: 600; cursor: pointer;
  }
  .subview-tab.active { background: var(--accent-soft); color: var(--text-strong); border: 1px solid var(--accent-border); }

  .storage-drives-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 10px; }
  .storage-drive-card {
    background: var(--glass-card); border: 1px solid var(--border-glass);
    border-radius: var(--r-md); padding: 12px; display: flex; flex-direction: column; gap: 8px;
  }
  .storage-bar-track {
    height: 8px; border-radius: 999px; background: var(--pill-bg); overflow: hidden; display: flex;
  }
  .storage-bar-games { background: var(--accent); height: 100%; }
  .storage-bar-other { background: rgba(148,163,184,0.35); height: 100%; }
  .storage-table { display: flex; flex-direction: column; gap: 6px; }
  .storage-row {
    display: grid; grid-template-columns: minmax(170px, 1.3fr) minmax(160px, 1.5fr) 92px 130px;
    gap: 10px; align-items: center; padding: 9px 12px;
    background: var(--glass-card); border: 1px solid var(--border-glass); border-radius: var(--r-sm);
    font-size: 12.5px;
  }
  @media (max-width: 820px) { .storage-row { grid-template-columns: 1fr auto; } }

  .rec-strip { display: grid; grid-template-columns: repeat(auto-fill, minmax(230px, 1fr)); gap: 10px; }
  .rec-card {
    background: var(--glass-card); border: 1px solid var(--border-glass); border-radius: var(--r-md);
    padding: 10px; display: flex; gap: 10px; align-items: flex-start; transition: border-color 0.16s ease;
  }
  .rec-card:hover { border-color: var(--border-strong); }
  .rec-thumb { width: 52px; height: 70px; border-radius: 6px; object-fit: cover; background: var(--pill-bg); flex-shrink: 0; }
  .rec-reason { font-size: 11px; color: var(--accent); margin-top: 2px; line-height: 1.35; }

  .adv-search-list { display: flex; flex-direction: column; gap: 4px; max-height: 360px; overflow-y: auto; }
  .adv-search-item {
    display: flex; align-items: center; justify-content: space-between; gap: 10px;
    padding: 8px 10px; border-radius: var(--r-sm); border: 1px solid transparent; cursor: pointer;
    background: var(--glass-card);
  }
  .adv-search-item:hover, .adv-search-item.active { border-color: var(--accent-border); background: var(--accent-soft); }

  .smart-rule-row {
    display: grid; grid-template-columns: 1.1fr 0.9fr 1.2fr auto; gap: 6px; align-items: center;
  }
  .notif-item {
    display: flex; gap: 10px; justify-content: space-between; align-items: flex-start;
    padding: 10px 12px; border-radius: var(--r-sm); background: var(--glass-card);
    border: 1px solid var(--border-glass);
  }
  .notif-item.unread { border-color: var(--accent-border); background: var(--accent-soft); }

  /* Global Dark-Theme Form Controls & Accessibility */
  input:not([type="checkbox"]):not([type="radio"]):not([type="range"]):not([type="color"]):not(.search-input),
  textarea,
  select:not(.select-input) {
    background: var(--input-bg);
    color: var(--text-strong);
    border: 1px solid var(--border-glass);
    border-radius: var(--r-sm);
    padding: 7px 10px;
    font-size: 12.5px;
    font-family: inherit;
    user-select: text;
    transition: border-color 0.14s ease, background 0.14s ease;
  }
  input::placeholder, textarea::placeholder { color: var(--dim); opacity: 0.92; }
  input:not([type="range"]):not([type="color"]):not(.search-input):focus,
  textarea:focus,
  select:focus {
    outline: none;
    border-color: var(--accent);
  }
  body:not([data-theme="iphone"]):not([data-theme="dimlight"]) { color-scheme: dark; }
  body[data-theme="iphone"], body[data-theme="dimlight"] { color-scheme: light; }

  /* UI Density, Border Intensity & Animation Preferences */
  body[data-density="compact"] .center-pane { padding: 11px 14px; gap: 10px; }
  body[data-density="compact"] .setting-row { padding: 8px 2px; gap: 10px; }
  body[data-density="compact"] .details-panel { padding: 11px 13px; }
  body[data-density="compact"] .game-grid { gap: 9px; }
  body[data-density="spacious"] .center-pane { padding: 20px 24px; gap: 16px; }
  body[data-density="spacious"] .setting-row { padding: 15px 4px; }
  body[data-density="spacious"] .details-panel { padding: 17px 20px; }
  body[data-density="spacious"] .game-grid { gap: 16px; }

  body[data-borders="subtle"]:not([data-theme="iphone"]):not([data-theme="dimlight"]) {
    --border-glass: rgba(255, 255, 255, 0.045);
    --border-highlight: rgba(255, 255, 255, 0.11);
  }
  body[data-borders="crisp"]:not([data-theme="iphone"]):not([data-theme="dimlight"]) {
    --border-glass: rgba(255, 255, 255, 0.16);
    --border-highlight: rgba(255, 255, 255, 0.30);
  }
  body[data-anim="reduced"] * { transition-duration: 0.06s !important; }
  body[data-anim="none"] * { animation: none !important; transition: none !important; }

  /* Redesigned Gaming Profile & Showcase */
  .profile-hero {
    display: flex; gap: 18px; align-items: center; padding: 18px 20px;
    background: var(--glass-card); border: 1px solid var(--border-glass); border-radius: var(--r-md);
    flex-wrap: wrap;
  }
  .profile-avatar {
    width: 68px; height: 68px; border-radius: var(--r-md); object-fit: cover;
    background: var(--pill-bg); border: 1px solid var(--border-highlight);
    display: flex; align-items: center; justify-content: center;
    font-size: 22px; font-weight: 700; color: var(--text-strong); flex-shrink: 0;
  }
  .profile-meta-line { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; margin-top: 2px; }
  .profile-level-pill {
    font-size: 11px; font-weight: 600; padding: 2px 8px; border-radius: var(--r-sm);
    background: var(--nav-active); color: var(--accent); border: 1px solid var(--border-glass);
  }
  .profile-edit-panel {
    display: grid; grid-template-columns: 1.15fr 1fr; gap: 16px;
    padding: 16px 18px; border-radius: var(--r-md);
    background: var(--glass-card); border: 1px solid var(--border-highlight);
  }
  @media (max-width: 820px) { .profile-edit-panel { grid-template-columns: 1fr; } }
  .profile-edit-col { display: flex; flex-direction: column; gap: 10px; min-width: 0; }
  .profile-order-row {
    display: flex; align-items: center; justify-content: space-between; gap: 8px;
    padding: 6px 9px; border-radius: var(--r-sm);
    background: var(--input-bg); border: 1px solid var(--border-glass); font-size: 12.5px;
  }
  .profile-showcase-grid {
    display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: 10px;
  }
  .profile-showcase-item {
    display: flex; gap: 10px; align-items: center; padding: 9px 10px;
    border-radius: var(--r-sm); background: var(--input-bg);
    border: 1px solid var(--border-glass); cursor: pointer; transition: border-color 0.14s ease;
  }
  .profile-showcase-item:hover { border-color: var(--border-highlight); }

  /* Polished Settings Category Header & Checkbox Strips */
  .settings-pane-head {
    display: flex; justify-content: space-between; align-items: center; gap: 10px;
    padding-bottom: 10px; margin-bottom: 4px; border-bottom: 1px solid var(--border-glass);
  }
  .settings-pane-head h3 { font-size: 14px; font-weight: 600; color: var(--text-strong); margin: 0; }
  .settings-pane-head p { font-size: 11.5px; color: var(--dim); margin: 2px 0 0; }
  .setting-checks-grid { display: flex; gap: 8px; flex-wrap: wrap; }
  .setting-check-pill {
    display: inline-flex; align-items: center; gap: 6px; padding: 5px 10px;
    border-radius: var(--r-sm); background: var(--input-bg); border: 1px solid var(--border-glass);
    font-size: 12px; color: var(--text); cursor: pointer;
  }
  .setting-check-pill input[type="checkbox"] { accent-color: var(--accent); cursor: pointer; }
  .perf-grid.perf-4 { grid-template-columns: repeat(4, minmax(0, 1fr)); }
</style>
</head>
<body data-theme="indigo" data-ui="desktop">
<div class="ambient-canvas">
  <div id="customBgLayer" class="custom-bg-layer"></div>
  <div id="customBgDim" class="custom-bg-dim"></div>
  <div class="orb orb-1"></div>
  <div class="orb orb-2"></div>
  <div class="orb orb-3"></div>
</div>

<div class="app-shell">
  <!-- LEFT NAVIGATION SIDEBAR -->
  <aside class="sidebar">
    <div>
      <div class="brand">
        <img src="/app-icon.png" alt="ChronoPlay" title="ChronoPlay" style="width:22px; height:22px; border-radius:4px; object-fit:cover; flex-shrink:0;" />
        <span class="brand-title">ChronoPlay</span>
        <span class="brand-ver">v2.7</span>
        <div style="margin-left:auto; display:flex; align-items:center; gap:3px;">
          <button id="btnAdvSearchSide" class="nav-add-btn" title="Advanced Search (Ctrl+K)" aria-label="Advanced Search" onclick="openAdvancedSearch()" style="width:24px; height:24px;">
            <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
          </button>
          <button id="btnNotifSide" class="nav-add-btn" title="Notifications" aria-label="Notifications" onclick="openNotificationsModal()" style="position:relative; width:24px; height:24px;">
            <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"/><path d="M13.73 21a2 2 0 0 1-3.46 0"/></svg>
            <span id="notifBadgeSide" class="notif-badge">0</span>
          </button>
        </div>
      </div>

      <div class="nav-group nav-primary">
        <button class="nav-btn active" id="btnNavHome" onclick="openHome()"><span class="nav-left-inner"><svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><polyline points="9 22 9 12 15 12 15 22"/></svg> Home</span></button>
        <button class="nav-btn" id="btnNavLibrary" onclick="openLibrary()"><span class="nav-left-inner"><svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="7"/><rect x="14" y="3" width="7" height="7"/><rect x="14" y="14" width="7" height="7"/><rect x="3" y="14" width="7" height="7"/></svg> Library</span></button>
        <button class="nav-btn" id="btnNavStats" onclick="openStatistics('overview')"><span class="nav-left-inner"><svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 3v18h18"/><rect x="7" y="10" width="3" height="7"/><rect x="12" y="6" width="3" height="11"/><rect x="17" y="13" width="3" height="4"/></svg> Statistics</span></button>
        <button class="nav-btn" id="btnNavTimeline" onclick="openTimeline()"><span class="nav-left-inner"><svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><polyline points="12 7 12 12 15 14"/></svg> Timeline &amp; History</span></button>
        <button class="nav-btn" id="btnNavStorage" onclick="openStorage()"><span class="nav-left-inner"><svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5v14c0 1.66 4 3 9 3s9-1.34 9-3V5"/><path d="M3 12c0 1.66 4 3 9 3s9-1.34 9-3"/></svg> Storage</span></button>
        <button class="nav-btn" id="btnNavProfile" onclick="openProfile()"><span class="nav-left-inner"><svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/></svg> Profile</span></button>
      </div>

      <div class="nav-group">
        <div class="nav-label">
          <span>My Games</span>
          <button class="nav-add-btn" title="New Category" aria-label="New Category" onclick="promptNewCollection()">+</button>
        </div>
        <div id="collectionNav"></div>
      </div>

      <div class="nav-group">
        <div class="nav-label">
          <span>Smart Collections</span>
          <button class="nav-add-btn" title="New Smart Collection" aria-label="New Smart Collection" onclick="openSmartCollectionModal()">+</button>
        </div>
        <div id="smartCollectionNav"></div>
      </div>

      <div class="nav-group">
        <div class="nav-label">Quick Launch</div>
        <div id="quickLaunchNav" style="display:flex; flex-direction:column; gap:2px;"></div>
      </div>

      <div class="nav-group">
        <div class="nav-label">Theme</div>
        <div class="theme-dots">
          <div class="theme-dot" data-t="iphone" style="background:#f8fafc;" title="Light (Bright)" onclick="setTheme('iphone')"></div>
          <div class="theme-dot" data-t="dimlight" style="background:#bfc7d4;" title="Light (Dimmed)" onclick="setTheme('dimlight')"></div>
          <div class="theme-dot" data-t="dark" style="background:#181a20;" title="Graphite Dark" onclick="setTheme('dark')"></div>
          <div class="theme-dot active" data-t="indigo" style="background:#5e6ad2;" title="Slate (Default)" onclick="setTheme('indigo')"></div>
          <div class="theme-dot" data-t="cyberpunk" style="background:#d946ef;" title="Rose &amp; Cyan" onclick="setTheme('cyberpunk')"></div>
          <div class="theme-dot" data-t="emerald" style="background:#10b981;" title="Emerald" onclick="setTheme('emerald')"></div>
          <div class="theme-dot" data-t="amber" style="background:#d97706;" title="Amber" onclick="setTheme('amber')"></div>
          <div class="theme-dot" data-t="transparent" style="background:rgba(56,189,248,0.28); border-style:dashed;" title="Translucent Glass (May affect performance)" onclick="setTheme('transparent')"></div>
        </div>
      </div>
    </div>

    <div class="sidebar-footer">
      <button class="btn primary" onclick="runAutoScan()"><svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg> Auto-Scan PC</button>
      <div style="display:flex; gap:5px;">
        <button class="btn" style="flex:1;" onclick="openSettings('appearance')"><svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9c.26.6.84 1 1.51 1H21a2 2 0 1 1 0 4h-.09c-.67 0-1.25.4-1.51 1z"/></svg> Settings</button>
        <button id="btnUndoSide" class="btn ghost-sm" onclick="undoLastAction()" title="Undo last action (Ctrl+Z)" disabled style="opacity:0.45; width:30px; padding:0;"><svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="9 14 4 9 9 4"/><path d="M20 20v-7a4 4 0 0 0-4-4H4"/></svg></button>
      </div>
      <button class="credit-link" title="Open GitHub profile" onclick="askOpenGithub()">by KingPlutoRequiem</button>
    </div>
  </aside>

  <!-- CENTER WORKSPACE (HOME, LIBRARY, DETAILS, TIMELINE, STATS, SETTINGS) -->
  <main class="center-pane">
    <!-- DEDICATED PERSONALIZED HOME LANDING PAGE -->
    <div id="homeView" class="home-page open"></div>

    <div id="libraryView" style="display:none; flex-direction:column; gap:13px; flex:1; min-height:0;">
      <div id="compactHeaderBar">
        <div style="display:flex; align-items:center; gap:8px; min-width:0;">
          <img src="/app-icon.png" alt="CP" style="width:18px; height:18px; border-radius:4px;" />
          <strong style="font-size:13px; color:var(--text-strong);">ChronoPlay Compact</strong>
          <span id="compactActivePill" style="font-size:11px; color:var(--dim); white-space:nowrap; overflow:hidden; text-overflow:ellipsis;"></span>
        </div>
        <div style="display:flex; gap:6px; align-items:center;">
          <button class="btn ghost-sm" onclick="openAdvancedSearch()" title="Advanced Search (Ctrl+K)">Search</button>
          <button class="btn primary" style="padding:4px 10px; font-size:11.5px;" onclick="toggleCompactMode(false)">Full View</button>
        </div>
      </div>
      <div id="compactQuickTabs">
        <button class="subview-tab active" id="cmpTabAll" onclick="setCompactQuickFilter('ALL')">All</button>
        <button class="subview-tab" id="cmpTabFav" onclick="setCompactQuickFilter('FAVORITES')">Favorites</button>
        <button class="subview-tab" id="cmpTabRecent" onclick="setCompactQuickFilter('RECENT')">Recent</button>
        <button class="subview-tab" id="cmpTabPlayNext" onclick="setCompactQuickFilter('BACKLOG')">Play Next</button>
      </div>
      <!-- IMAGE 4 STYLE TOOLBAR -->
      <div class="top-toolbar">
        <div class="toolbar-left">
          <div class="search-pill-wrap">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="var(--dim)" stroke-width="2" stroke-linecap="round"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
            <input id="searchBox" class="search-input" placeholder="Search games, genre, or .exe (Ctrl+F)..." oninput="scheduleSearchRender()" />
          </div>
          <button class="btn" style="height:33px;" onclick="openModal()" title="Add game with full configuration form">+ Add Game</button>
          <button class="btn ghost-sm" style="height:33px;" onclick="toggleQuickAdd()" title="Add game inline">Quick Add</button>
        </div>

        <div class="toolbar-icon-group">
          <button id="btnRandomGame" class="tool-square-btn" data-tip="Pick a random game" aria-label="Pick a random game" onclick="pickRandomGame()">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="18" height="18" rx="3"/><circle cx="8.5" cy="8.5" r="1.2" fill="currentColor"/><circle cx="15.5" cy="8.5" r="1.2" fill="currentColor"/><circle cx="12" cy="12" r="1.2" fill="currentColor"/><circle cx="8.5" cy="15.5" r="1.2" fill="currentColor"/><circle cx="15.5" cy="15.5" r="1.2" fill="currentColor"/></svg>
          </button>
          <button id="btnSelectMode" class="tool-square-btn" data-tip="Multi-select (Ctrl+A / Ctrl+Click)" aria-label="Multi-select mode" onclick="toggleSelectMode()">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><polyline points="9 11 12 14 22 4"/><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"/></svg>
          </button>
          <button id="btnFilterPop" class="tool-square-btn" data-tip="Filter games" aria-label="Filter games" onclick="toggleToolPopover('filterPopover', event)">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><polygon points="22 3 2 3 10 12.46 10 19 14 21 14 12.46 22 3"/></svg>
            <span class="tool-dot"></span>
          </button>
          <button id="btnSortPop" class="tool-square-btn" data-tip="Sort library" aria-label="Sort library" onclick="toggleToolPopover('sortPopover', event)">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M3 6h13"/><path d="M3 12h9"/><path d="M3 18h5"/><path d="M18 6v12"/><path d="m15 15 3 3 3-3"/></svg>
            <span class="tool-dot"></span>
          </button>
          <button id="btnViewToggle" class="tool-square-btn" data-tip="Switch Grid / List view" aria-label="Toggle Grid or List view" onclick="toggleViewMode()">
            <svg id="viewToggleIcon" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/></svg>
          </button>
          <button id="btnCheckUpdatesTop" class="tool-square-btn" data-tip="Check Game Updates" aria-label="Check Game Updates" onclick="checkLibraryUpdates(true)">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-2.12-9.36L23 10"/></svg>
          </button>
          <button id="btnCompactTop" class="tool-square-btn" data-tip="Compact Mini Launcher" aria-label="Toggle Compact Mode" onclick="toggleCompactMode()">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><polyline points="4 14 10 14 10 20"/><polyline points="20 10 14 10 14 4"/><line x1="14" y1="10" x2="21" y2="3"/><line x1="3" y1="21" x2="10" y2="14"/></svg>
          </button>
          <button id="btnSettingsTop" class="tool-square-btn" data-tip="Settings" aria-label="Open Settings" onclick="openSettings('appearance')">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9c.26.6.84 1 1.51 1H21a2 2 0 1 1 0 4h-.09c-.67 0-1.25.4-1.51 1z"/></svg>
          </button>
        </div>

        <!-- FILTER POPOVER -->
        <div id="filterPopover" class="tool-popover" onclick="event.stopPropagation()">
          <div class="pop-title">Status Filter</div>
          <select id="statusFilter" class="select-input" onchange="renderFromCache()">
            <option value="all">All Games</option>
            <option value="installed">Installed (Ready)</option>
            <option value="running">Currently Running</option>
            <option value="favorites">Favorites Only</option>
            <option value="missing">Missing Files</option>
            <option value="unplayed">Unplayed (0m)</option>
            <option value="updates">Updates Available</option>
          </select>
          <div class="pop-title">Genre Filter</div>
          <select id="genreFilter" class="select-input" onchange="renderFromCache()">
            <option value="all">All Genres</option>
          </select>
          <button class="btn ghost-sm" onclick="clearFilters()">Reset Filters</button>
        </div>

        <!-- SORT POPOVER -->
        <div id="sortPopover" class="tool-popover" style="width:220px;" onclick="event.stopPropagation()">
          <div class="pop-title">Sort Library By</div>
          <button class="pop-option" data-sort="recent" onclick="setSort('recent')">Recently Played</button>
          <button class="pop-option" data-sort="alpha" onclick="setSort('alpha')">Name (A &rarr; Z)</button>
          <button class="pop-option" data-sort="genre" onclick="setSort('genre')">Genre</button>
          <button class="pop-option" data-sort="playtime" onclick="setSort('playtime')">Most Played</button>
          <button class="pop-option" data-sort="sessions" onclick="setSort('sessions')">Most Sessions</button>
        </div>
      </div>

      <!-- INLINE QUICK ADD DRAWER -->
      <div id="quickAddDrawer" class="quick-add-drawer">
        <input id="qaTitle" placeholder="Game Title..." style="flex:1.2; min-width:130px;" />
        <input id="qaPath" placeholder="Executable path (.exe)..." style="flex:1.6; min-width:160px;" />
        <button class="btn ghost-sm" onclick="quickAddBrowse()">Browse...</button>
        <input id="qaArgs" placeholder="Launch args (optional)" style="flex:1; min-width:120px;" />
        <button class="btn primary" style="padding:6px 12px;" onclick="submitQuickAdd()">Add</button>
        <button class="btn ghost-sm" onclick="openModal()" title="Full Add/Edit Form">Full Form</button>
        <button class="btn ghost-sm" onclick="toggleQuickAdd()">&#10005;</button>
      </div>

      <div class="lib-subheader">
        <div style="display:flex; align-items:center; gap:10px; flex-wrap:wrap;">
          <h2 id="libHeaderTitle">All Games</h2>
          <div id="activeFilterChips" class="active-filters-strip"></div>
          <span id="brokenWarnBadge" class="warn-chip" style="display:none;" onclick="filterToBroken()" title="Click to show games with missing executables"></span>
        </div>
        <span id="filteredCount" style="font-size:12px; color:var(--dim);">0 games</span>
      </div>

      <div class="center-scroll">
        <div id="emptyWelcome" class="empty-welcome">
          <div class="empty-welcome-head">
            <img src="/app-icon.png" alt="ChronoPlay" class="empty-welcome-icon" />
            <div style="min-width:0;">
              <h2 class="empty-welcome-title">Your library is empty</h2>
              <p class="empty-welcome-desc">
                Add a game executable manually or scan installed PC launchers to track playtime, organize collections, and manage save backups.
              </p>
            </div>
          </div>
          <div class="empty-welcome-actions">
            <button class="btn primary" onclick="openModal()"><svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg> Add Game</button>
            <button class="btn" onclick="runAutoScan()"><svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg> Scan for Games</button>
          </div>
          <div class="empty-welcome-hint">
            <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" style="flex-shrink:0;"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>
            <span>You can also drag and drop any <strong>.exe</strong> file into this window to add it.</span>
          </div>
        </div>
        <div id="gameList" class="game-grid"></div>
        <div id="libraryShelves" style="display:flex; flex-direction:column; gap:18px;"></div>
      </div>

      <div id="bulkBar" class="bulk-bar">
        <span id="bulkCount" style="font-size:12.5px; font-weight:600; color:var(--text-strong);">0 selected</span>
        <div style="display:flex; gap:6px; flex-wrap:wrap;">
          <button class="btn ghost-sm" onclick="bulkAction('pin')">+ Quick Launch</button>
          <button class="btn ghost-sm" onclick="bulkAddCategory()">+ Category</button>
          <button class="btn ghost-sm" onclick="bulkMoveCategory()">Move Category</button>
          <button class="btn ghost-sm" onclick="bulkEditProps()">Edit Genre/Args</button>
          <button class="btn danger" style="padding:5px 10px; font-size:11.5px;" onclick="bulkRemove()">Remove Selected</button>
          <button class="btn ghost-sm" onclick="clearSelection()">Esc</button>
        </div>
      </div>

      <button class="fab-add" title="Quick Add Game" onclick="toggleQuickAdd()">+</button>
    </div>

    <!-- DEDICATED GAME DETAILS VIEW -->
    <div id="gameDetailsView" class="details-view"></div>

    <!-- DEDICATED GAMING TIMELINE VIEW -->
    <div id="timelineView" class="timeline-page"></div>

    <!-- DEDICATED COMPREHENSIVE STATISTICS VIEW -->
    <div id="statsView" class="stats-page"></div>

    <!-- DEDICATED STORAGE MANAGEMENT VIEW -->
    <div id="storageView" class="stats-page"></div>

    <!-- DEDICATED GAMING PROFILE & SHOWCASE VIEW -->
    <div id="profileView" class="stats-page"></div>

    <!-- DEDICATED FULL SETTINGS PAGE -->
    <div id="settingsView" class="settings-page">
      <div class="details-topbar">
        <button class="btn ghost-sm" onclick="closeSettings()">&larr; Back to Library</button>
        <h2 style="font-size:16px; color:var(--text-strong);">ChronoPlay Settings</h2>
        <span style="font-size:11.5px; color:var(--dim);">Changes save automatically</span>
      </div>
      <div class="settings-shell">
        <div class="settings-nav">
          <button class="settings-nav-btn active" data-tab="appearance" onclick="switchSettingsTab('appearance')">Appearance</button>
          <button class="settings-nav-btn" data-tab="layout" onclick="switchSettingsTab('layout')">Layout</button>
          <button class="settings-nav-btn" data-tab="library" onclick="switchSettingsTab('library')">Library</button>
          <button class="settings-nav-btn" data-tab="profile" onclick="switchSettingsTab('profile')">Profile</button>
          <button class="settings-nav-btn" data-tab="tracking" onclick="switchSettingsTab('tracking')">Tracking &amp; Perf</button>
          <button class="settings-nav-btn" data-tab="launching" onclick="switchSettingsTab('launching')">Launching</button>
          <button class="settings-nav-btn" data-tab="notifications" onclick="switchSettingsTab('notifications')">Notifications</button>
          <button class="settings-nav-btn" data-tab="general" onclick="switchSettingsTab('general')">General &amp; Input</button>
          <button class="settings-nav-btn" data-tab="data" onclick="switchSettingsTab('data')">Data</button>
          <button class="settings-nav-btn" data-tab="about" onclick="switchSettingsTab('about')">About</button>
        </div>

        <div class="settings-body">
          <!-- APPEARANCE -->
          <div id="stab-appearance" class="settings-pane active">
            <div class="settings-pane-head">
              <div><h3>Appearance &amp; Visual Theme</h3><p>Style, theme palette, UI density, borders, typography, and motion behavior</p></div>
              <button class="btn ghost-sm" onclick="askResetSettings('appearance')">Reset Appearance</button>
            </div>
            <div class="setting-row">
              <div class="setting-info"><strong>Interface Style</strong><span>Choose between Classic Desktop and Frosted Glass layouts</span></div>
              <select id="setUiStyle" class="select-input" style="width:185px;" onchange="updateSetting('uiStyle', this.value)">
                <option value="desktop">Desktop (Clean)</option>
                <option value="glass">Frosted Glass (Original)</option>
              </select>
            </div>
            <div class="setting-row">
              <div class="setting-info"><strong>Appearance Theme</strong><span>Choose a desktop color scheme or translucent window</span></div>
              <select id="setThemeSelect" class="select-input" style="width:185px;" onchange="setTheme(this.value)">
                <option value="iphone">Light (Bright)</option>
                <option value="dimlight">Light (Dimmed)</option>
                <option value="dark">Graphite Dark</option>
                <option value="indigo">Slate (Default)</option>
                <option value="cyberpunk">Rose &amp; Cyan</option>
                <option value="emerald">Emerald</option>
                <option value="amber">Amber</option>
                <option value="transparent">Translucent Glass (May affect performance)</option>
              </select>
            </div>
            <div class="setting-row" style="flex-direction:column; align-items:stretch; gap:8px;">
              <div style="display:flex; justify-content:space-between; align-items:center;">
                <div class="setting-info"><strong>Accent Color</strong><span>Single highlight color used across active states, tabs, and primary actions</span></div>
                <span id="accentPreviewPill" class="profile-level-pill">Live Accent Preview</span>
              </div>
              <div class="swatch-row">
                <button class="swatch-btn" style="background:#5e6ad2;" onclick="updateSetting('accentColor','#5e6ad2')" title="Slate Indigo"></button>
                <button class="swatch-btn" style="background:#2563eb;" onclick="updateSetting('accentColor','#2563eb')" title="Blue"></button>
                <button class="swatch-btn" style="background:#10b981;" onclick="updateSetting('accentColor','#10b981')" title="Emerald"></button>
                <button class="swatch-btn" style="background:#e11d48;" onclick="updateSetting('accentColor','#e11d48')" title="Crimson"></button>
                <button class="swatch-btn" style="background:#d97706;" onclick="updateSetting('accentColor','#d97706')" title="Amber"></button>
                <button class="swatch-btn" style="background:#0891b2;" onclick="updateSetting('accentColor','#0891b2')" title="Teal"></button>
                <input id="setAccentPicker" type="color" style="width:28px; height:22px; padding:0; border:none; background:transparent; cursor:pointer;" onchange="updateSetting('accentColor', this.value)" />
                <button class="btn ghost-sm" onclick="updateSetting('accentColor','')">Default</button>
              </div>
            </div>
            <div class="setting-row">
              <div class="setting-info"><strong>UI Density &amp; Borders</strong><span>Adjust interface spacing and hairline border contrast</span></div>
              <div style="display:flex; gap:6px;">
                <select id="setUiDensity" class="select-input" style="width:125px;" onchange="updateSetting('uiDensity', this.value)">
                  <option value="compact">Compact</option>
                  <option value="comfortable">Comfortable</option>
                  <option value="spacious">Spacious</option>
                </select>
                <select id="setBorderIntensity" class="select-input" style="width:115px;" onchange="updateSetting('borderIntensity', this.value)">
                  <option value="subtle">Subtle</option>
                  <option value="default">Default</option>
                  <option value="crisp">Crisp</option>
                </select>
              </div>
            </div>
            <div class="setting-row">
              <div class="setting-info"><strong>Animations &amp; Reduced Motion</strong><span>Control transition smoothness or disable animations completely to save CPU/GPU</span></div>
              <select id="setAnimationLevel" class="select-input" style="width:160px;" onchange="updateSetting('animationLevel', this.value)">
                <option value="full">Full Transitions</option>
                <option value="reduced">Reduced Motion</option>
                <option value="none">Disabled (Zero Motion)</option>
              </select>
            </div>
            <div class="setting-row" style="flex-direction:column; align-items:stretch; gap:8px;">
              <div class="setting-info"><strong>Custom Background</strong><span>Use any local image, URL, or game banner as backdrop</span></div>
              <div class="input-row">
                <input id="setBgInput" class="search-input" style="background:var(--input-bg); border:1px solid var(--border-glass); border-radius:9px; padding:7px 10px;" placeholder="Image URL or /assets/... (empty = theme backdrop)" onchange="updateSetting('customBg', this.value.trim())" />
                <button class="btn ghost-sm" onclick="browseCustomBg()">Browse</button>
                <button class="btn ghost-sm" onclick="updateSetting('customBg','')">Clear</button>
              </div>
              <div style="display:grid; grid-template-columns:1fr 1fr; gap:10px; padding-top:4px;">
                <div>
                  <div class="field-label" style="margin-bottom:4px;">Background Blur (<span id="lblBgBlur">18</span>px)</div>
                  <input id="setBgBlur" type="range" min="0" max="36" value="18" oninput="document.getElementById('lblBgBlur').textContent=this.value; previewBgStyle()" onchange="updateSetting('bgBlur', Number(this.value))" />
                </div>
                <div>
                  <div class="field-label" style="margin-bottom:4px;">Background Dimming (<span id="lblBgDim">45</span>%)</div>
                  <input id="setBgDim" type="range" min="10" max="85" value="45" oninput="document.getElementById('lblBgDim').textContent=this.value; previewBgStyle()" onchange="updateSetting('bgDim', Number(this.value)/100)" />
                </div>
              </div>
            </div>
            <div class="setting-row">
              <div class="setting-info"><strong>Application Font</strong><span>Choose a desktop font or import a custom .ttf / .otf / .woff file</span></div>
              <div style="display:flex; gap:6px; align-items:center;">
                <select id="setFontSelect" class="select-input" style="width:185px;" onchange="updateSetting('fontFamily', this.value)"></select>
                <button class="btn ghost-sm" onclick="importCustomFont()">Import Font...</button>
                <button id="btnRemoveFont" class="btn ghost-sm" style="display:none; color:var(--red);" title="Remove active custom font" onclick="deleteActiveCustomFont()">&#10005;</button>
              </div>
            </div>
          </div>

          <!-- LAYOUT & HOME / LIBRARY DISPLAY -->
          <div id="stab-layout" class="settings-pane">
            <div class="settings-pane-head">
              <div><h3>Layout &amp; Game Cards</h3><p>Control window mode, Home modules, Library grid/list view, sorting, and card overlays</p></div>
              <button class="btn ghost-sm" onclick="askResetSettings('layout')">Reset Layout</button>
            </div>
            <div class="setting-row">
              <div class="setting-info"><strong>Compact Mini-Launcher Mode</strong><span>Streamlined mini bar (450&times;740) focused on search and quick launch</span></div>
              <button id="setCompactBtn" class="btn ghost-sm" onclick="toggleCompactMode()">OFF</button>
            </div>
            <div class="setting-row">
              <div class="setting-info"><strong>Default View, Sort &amp; Filter</strong><span>Customize how your Library opens and sorts games</span></div>
              <div style="display:flex; gap:6px; flex-wrap:wrap; justify-content:flex-end;">
                <select id="setViewMode" class="select-input" style="width:95px;" onchange="updateSetting('viewMode', this.value)">
                  <option value="grid">Grid</option>
                  <option value="list">List</option>
                </select>
                <select id="setDefaultSort" class="select-input" style="width:135px;" onchange="updateSetting('defaultSort', this.value); setSort(this.value);">
                  <option value="recent">Recently Played</option>
                  <option value="alpha">Name (A-Z)</option>
                  <option value="genre">Genre</option>
                  <option value="playtime">Most Played</option>
                  <option value="sessions">Most Sessions</option>
                </select>
                <select id="setDefaultFilter" class="select-input" style="width:130px;" onchange="updateSetting('defaultFilter', this.value); applyDefaultFilterToToolbar();">
                  <option value="all">Filter: All</option>
                  <option value="installed">Installed</option>
                  <option value="favorites">Favorites</option>
                  <option value="unplayed">Unplayed</option>
                  <option value="updates">Updates</option>
                </select>
              </div>
            </div>
            <div class="setting-row">
              <div class="setting-info"><strong>Game Tile Size &amp; Appearance</strong><span>Auto adapts grid density to your library size or locks card dimensions</span></div>
              <div style="display:flex; gap:6px;">
                <select id="setCardSize" class="select-input" style="width:130px;" onchange="updateSetting('cardSize', this.value)">
                  <option value="auto">Auto (Adaptive)</option>
                  <option value="compact">Compact</option>
                  <option value="balanced">Medium</option>
                  <option value="large">Large</option>
                </select>
                <select id="setCardStyle" class="select-input" style="width:130px;" onchange="updateSetting('cardStyle', this.value)">
                  <option value="rounded">Standard (8px)</option>
                  <option value="sharp">Compact (4px)</option>
                  <option value="neon">Accent Border</option>
                </select>
              </div>
            </div>
            <div class="setting-row" style="flex-direction:column; align-items:stretch; gap:8px;">
              <div class="setting-info"><strong>Visible Game Card Elements</strong><span>Choose which badges, indicators, and metadata appear on library tiles</span></div>
              <div class="setting-checks-grid">
                <label class="setting-check-pill"><input id="chkCardPlaytime" type="checkbox" onchange="updateSetting('cardShowPlaytime', this.checked)" /> Playtime</label>
                <label class="setting-check-pill"><input id="chkCardGenre" type="checkbox" onchange="updateSetting('cardShowGenre', this.checked)" /> Genre Label</label>
                <label class="setting-check-pill"><input id="chkCardStatus" type="checkbox" onchange="updateSetting('cardShowStatus', this.checked)" /> Status Pill</label>
                <label class="setting-check-pill"><input id="chkCardFav" type="checkbox" onchange="updateSetting('cardShowFav', this.checked)" /> Bookmark Button</label>
                <label class="setting-check-pill"><input id="chkCardUpdates" type="checkbox" onchange="updateSetting('cardShowUpdates', this.checked)" /> Update Badge</label>
              </div>
            </div>
            <div class="setting-row">
              <div class="setting-info"><strong>Discovery Shelves Below Grid</strong><span>Show Jump Back In &amp; Rediscover shelves under cards</span></div>
              <button id="setShelvesBtn" class="btn ghost-sm" onclick="toggleBoolSetting('showShelves')">ON</button>
            </div>
            <div class="setting-row">
              <div class="setting-info"><strong>Home Page Sections &amp; Ordering</strong><span>Toggle or reorder featured spotlight, queues, activity, and recommendations</span></div>
              <button class="btn ghost-sm" onclick="openHomeCustomizeModal()">Customize Home...</button>
            </div>
          </div>

          <!-- LIBRARY -->
          <div id="stab-library" class="settings-pane">
            <div class="settings-pane-head">
              <div><h3>Library, Metadata &amp; Updates</h3><p>Manage IGDB / SteamGridDB integrations, local folders, storage, and update checks</p></div>
              <button class="btn ghost-sm" onclick="askResetSettings('library')">Reset Library</button>
            </div>
            <div class="setting-row">
              <div class="setting-info"><strong>Metadata &amp; Online Notes Fetching</strong><span>Auto-identify newly added games and fetch missing covers &amp; metadata</span></div>
              <div style="display:flex; gap:6px; align-items:center;">
                <button id="setAutoMetaBtn" class="btn ghost-sm" onclick="toggleBoolSetting('autoFetchMeta')">ON</button>
                <button class="btn primary" style="padding:5px 10px; font-size:11.5px;" onclick="fetchMissingMetadata()">Fetch Missing</button>
              </div>
            </div>
            <div class="setting-row">
              <div class="setting-info">
                <strong>IGDB Metadata &amp; SteamGridDB Artwork</strong>
                <span id="metaProviderSummary">Configure local API credentials (stored in %LOCALAPPDATA%\ChronoPlay\api_credentials.json)</span>
                <div id="metaProviderChips" style="display:flex; gap:6px; flex-wrap:wrap; margin-top:5px;"></div>
              </div>
              <div style="display:flex; gap:6px; flex-wrap:wrap; justify-content:flex-end;">
                <button id="setIgdbBtn" class="btn ghost-sm" onclick="toggleBoolSetting('enableIgdbMeta')" title="Toggle IGDB metadata lookup">IGDB: ON</button>
                <button id="setSgdbBtn" class="btn ghost-sm" onclick="toggleBoolSetting('enableSgdbArt')" title="Toggle SteamGridDB artwork lookup">SGDB: ON</button>
                <button class="btn ghost-sm" onclick="toggleCredDrawer()">API Keys</button>
                <button class="btn ghost-sm" onclick="testMetadataConnections()">Test</button>
                <button class="btn ghost-sm" onclick="clearMetadataCache()">Clear Cache</button>
              </div>
            </div>
            <div id="credDrawer" class="cred-drawer">
              <div style="font-size:11.5px; color:var(--muted);">
                Credentials are stored locally in <code style="font-size:11px;">%LOCALAPPDATA%\ChronoPlay\api_credentials.json</code> (or env vars <code style="font-size:11px;">IGDB_CLIENT_ID</code>, <code style="font-size:11px;">IGDB_CLIENT_SECRET</code>, <code style="font-size:11px;">STEAMGRIDDB_API_KEY</code>) and never exported in backups.
              </div>
              <div class="modal-two-col">
                <div>
                  <div class="field-label" style="margin-bottom:4px;">IGDB (Twitch) Client ID</div>
                  <input id="inpIgdbId" placeholder="Leave blank to keep existing" autocomplete="off" />
                </div>
                <div>
                  <div class="field-label" style="margin-bottom:4px;">IGDB (Twitch) Client Secret</div>
                  <input id="inpIgdbSecret" type="password" placeholder="Leave blank to keep existing" autocomplete="off" />
                </div>
              </div>
              <div>
                <div class="field-label" style="margin-bottom:4px;">SteamGridDB API Key</div>
                <input id="inpSgdbKey" type="password" placeholder="Leave blank to keep existing" autocomplete="off" />
              </div>
              <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; flex-wrap:wrap;">
                <div style="display:flex; gap:6px;">
                  <button class="btn ghost-sm" onclick="clearServiceCred('igdb')">Clear IGDB</button>
                  <button class="btn ghost-sm" onclick="clearServiceCred('sgdb')">Clear SGDB</button>
                </div>
                <div style="display:flex; gap:6px;">
                  <button class="btn ghost-sm" onclick="toggleCredDrawer(false)">Close</button>
                  <button class="btn primary" style="padding:5px 12px; font-size:12px;" onclick="saveMetadataCredentials()">Save Credentials</button>
                </div>
              </div>
            </div>
            <div class="setting-row">
              <div class="setting-info"><strong>Offline Mode (Offline-First)</strong><span>Work completely offline using locally cached metadata and downloaded artwork</span></div>
              <button id="setOfflineBtn" class="btn ghost-sm" onclick="toggleBoolSetting('offlineMode')">OFF</button>
            </div>
            <div class="setting-row">
              <div class="setting-info"><strong>Duplicate &amp; Broken Shortcut Check</strong><span>Merge duplicate library entries or jump to missing .exe files</span></div>
              <div style="display:flex; gap:6px;">
                <button class="btn ghost-sm" onclick="findDuplicatesModal()">Find Duplicates</button>
                <button id="setBrokenBtn" class="btn ghost-sm" onclick="filterToBroken(); closeSettings();">Check Missing (0)</button>
              </div>
            </div>
            <div class="setting-row">
              <div class="setting-info"><strong>Game Scanning Folders</strong><span>Auto-scan Steam, Epic, GOG, Xbox &amp; custom folders</span></div>
              <button class="btn primary" style="padding:6px 12px; font-size:12px;" onclick="runAutoScan()">Scan PC Now</button>
            </div>
            <div id="settingsScanFolders" style="display:flex; flex-direction:column; gap:6px;"></div>
            <div><button class="btn ghost-sm" onclick="addCustomScanFolder()">+ Add Custom Game Folder</button></div>
            <div class="setting-row">
              <div class="setting-info"><strong>Storage Manager</strong><span>Inspect game disk sizes, drive usage, duplicate or missing folders</span></div>
              <button class="btn ghost-sm" onclick="openStorage(); closeSettings();">Open Storage</button>
            </div>
            <div class="setting-row">
              <div class="setting-info"><strong>Game Update Tracking</strong><span>Verify local Steam build IDs and check official patch news (never guesses unknown binaries)</span></div>
              <div style="display:flex; gap:6px; align-items:center;">
                <button id="setAutoUpdatesBtn" class="btn ghost-sm" onclick="toggleBoolSetting('autoCheckUpdates')">OFF</button>
                <select id="setUpdateHours" class="select-input" style="width:120px;" onchange="updateSetting('updateCheckHours', Number(this.value))">
                  <option value="6">Every 6h</option>
                  <option value="12">Every 12h</option>
                  <option value="24">Every 24h</option>
                  <option value="72">Every 3d</option>
                </select>
                <button class="btn primary" style="padding:5px 10px; font-size:11.5px;" onclick="checkLibraryUpdates(true)">Check Now</button>
              </div>
            </div>
            <div class="setting-row">
              <div class="setting-info"><strong>Recommendation Preferences</strong><span>Restore any previously dismissed or excluded library recommendations</span></div>
              <button class="btn ghost-sm" onclick="recAction('reset', ''); showToast('Recommendation filters cleared.');">Reset Hidden Picks</button>
            </div>
          </div>

          <!-- PROFILE -->
          <div id="stab-profile" class="settings-pane">
            <div class="settings-pane-head">
              <div><h3>Gaming Profile &amp; Showcase</h3><p>Customize your local profile display, avatar, visible stat sections, and layout order</p></div>
              <div style="display:flex; gap:6px;">
                <button class="btn ghost-sm" onclick="openProfile(); closeSettings();">Open Profile</button>
                <button class="btn ghost-sm" onclick="askResetSettings('profile')">Reset Profile Defaults</button>
              </div>
            </div>
            <div id="settingsProfileContainer"></div>
          </div>

          <!-- TRACKING -->
          <div id="stab-tracking" class="settings-pane">
            <div class="settings-pane-head">
              <div><h3>Tracking, Progression &amp; Hardware</h3><p>Playtime thresholds, Level &amp; XP curve, Mastery tiers, and optional RTSS FPS telemetry</p></div>
              <button class="btn ghost-sm" onclick="askResetSettings('tracking')">Reset Tracking</button>
            </div>
            <div class="setting-row">
              <div class="setting-info"><strong>Playtime Tracking</strong><span>Automatically detect &amp; time running games</span></div>
              <button id="setTrackingBtn" class="btn ghost-sm" onclick="toggleBoolSetting('trackingEnabled')">ON</button>
            </div>
            <div class="setting-row">
              <div class="setting-info"><strong>Alt-Tab Auto-Pause</strong><span>Pause timer when the game window loses focus</span></div>
              <button id="setBlurBtn" class="btn ghost-sm" onclick="toggleBlur()">ON</button>
            </div>
            <div class="setting-row">
              <div class="setting-info"><strong>Minimum Session Duration</strong><span>Ignore brief launches shorter than threshold</span></div>
              <select id="setMinSession" class="select-input" style="width:120px;" onchange="updateSetting('minSessionSeconds', Number(this.value))">
                <option value="5">5 seconds</option>
                <option value="15">15 seconds</option>
                <option value="30">30 seconds</option>
                <option value="60">60 seconds</option>
              </select>
            </div>
            <div class="setting-row">
              <div class="setting-info"><strong>Live Performance Dashboard (CPU / GPU / RAM)</strong><span>Show real-time hardware usage widget in the right panel</span></div>
              <button id="setPerfDashBtn" class="btn ghost-sm" onclick="toggleBoolSetting('showPerfMonitor')">OFF</button>
            </div>
            <div class="setting-row">
              <div class="setting-info"><strong>Performance Integration &amp; RTSS FPS</strong><span>Record lightweight session telemetry and optionally read RivaTuner (RTSS) FPS</span></div>
              <div style="display:flex; gap:6px; align-items:center; flex-wrap:wrap;">
                <button id="setPerfIntegBtn" class="btn ghost-sm" onclick="toggleBoolSetting('enablePerfIntegration')">OFF</button>
                <button id="setPerfRtssBtn" class="btn ghost-sm" onclick="toggleBoolSetting('perfIncludeRtss')">RTSS: OFF</button>
                <span id="setRtssStatus" style="font-size:11px; color:var(--dim);">Idle</span>
              </div>
            </div>
            <div class="setting-row">
              <div class="setting-info"><strong>Level &amp; XP Progression System</strong><span>Earn XP from valid tracked sessions using configurable progression rules</span></div>
              <div style="display:flex; gap:6px; align-items:center;">
                <button id="setXpEnabledBtn" class="btn ghost-sm" onclick="toggleBoolSetting('xpEnabled')">ON</button>
                <select id="setXpRate" class="select-input" style="width:125px;" onchange="updateSetting('xpPerMinute', Number(this.value))" title="XP awarded per minute of gameplay">
                  <option value="0.5">0.5 XP / min</option>
                  <option value="1">1 XP / min</option>
                  <option value="2">2 XP / min</option>
                  <option value="5">5 XP / min</option>
                </select>
                <select id="setLevelBaseXp" class="select-input" style="width:125px;" onchange="updateSetting('levelBaseXp', Number(this.value))" title="Base XP scaling factor">
                  <option value="50">Fast Curve (50)</option>
                  <option value="100">Standard (100)</option>
                  <option value="200">Steady (200)</option>
                </select>
              </div>
            </div>
            <div class="setting-row">
              <div class="setting-info"><strong>Streak Active-Day Minimum</strong><span>Minimum recorded playtime per local day to count toward streaks</span></div>
              <select id="setStreakMin" class="select-input" style="width:130px;" onchange="updateSetting('streakMinMinutes', Number(this.value))">
                <option value="1">1 minute</option>
                <option value="5">5 minutes</option>
                <option value="10">10 minutes</option>
                <option value="15">15 minutes</option>
                <option value="30">30 minutes</option>
              </select>
            </div>
            <div class="setting-row" style="flex-direction:column; align-items:stretch; gap:8px;">
              <div style="display:flex; justify-content:space-between; align-items:center; gap:8px;">
                <div class="setting-info"><strong>Mastery Tier Thresholds (Lifetime Hours)</strong><span>Minimum hours required for each tier (upper bound is next tier)</span></div>
                <div style="display:flex; gap:6px;">
                  <button class="btn ghost-sm" onclick="resetMasteryThresholds()">Reset</button>
                  <button class="btn primary" style="padding:4px 10px; font-size:11.5px;" onclick="saveMasteryThresholds()">Save Tiers</button>
                </div>
              </div>
              <div class="thresh-grid">
                <label class="thresh-box">Bronze (h)<input id="inpTierBronze" type="number" min="0.5" step="0.5" /></label>
                <label class="thresh-box">Silver (h)<input id="inpTierSilver" type="number" min="1" step="1" /></label>
                <label class="thresh-box">Gold (h)<input id="inpTierGold" type="number" min="2" step="1" /></label>
                <label class="thresh-box">Platinum (h)<input id="inpTierPlatinum" type="number" min="5" step="5" /></label>
                <label class="thresh-box">Diamond (h)<input id="inpTierDiamond" type="number" min="10" step="5" /></label>
              </div>
            </div>
            <div class="setting-row">
              <div class="setting-info"><strong>Clear Session History &amp; Reset Statistics</strong><span>Reset recorded playtime, streaks, XP &amp; session logs without deleting games</span></div>
              <div style="display:flex; gap:6px;">
                <button class="btn ghost-sm" onclick="exportData('csv')">Export CSV</button>
                <button class="btn danger" style="padding:6px 12px; font-size:12px;" onclick="askClearSessions()">Reset Statistics</button>
              </div>
            </div>
          </div>

          <!-- LAUNCHING -->
          <div id="stab-launching" class="settings-pane">
            <div class="setting-row" style="flex-direction:column; align-items:stretch; gap:8px;">
              <div class="setting-info"><strong>Default Launch Arguments</strong><span>Global arguments prepended to every game launch</span></div>
              <input id="setDefaultArgs" class="search-input" style="background:var(--input-bg); border:1px solid var(--border-glass); border-radius:9px; padding:7px 10px;" placeholder="e.g., -novid" onchange="updateSetting('defaultLaunchArgs', this.value.trim())" />
            </div>
            <div class="setting-row">
              <div class="setting-info"><strong>Quick Launch Shortcuts (Alt+1 to Alt+9)</strong><span>Launch pinned Quick Launch games with keyboard shortcuts</span></div>
              <button id="setShortcutsBtn" class="btn ghost-sm" onclick="toggleBoolSetting('quickShortcuts')">ON</button>
            </div>
            <div class="field-label" style="margin-top:2px;">Executable Management</div>
            <div id="settingsExeList" style="display:flex; flex-direction:column; gap:6px;"></div>
          </div>

          <!-- NOTIFICATIONS -->
          <div id="stab-notifications" class="settings-pane">
            <div class="settings-pane-head">
              <div><h3>Notification Preferences</h3><p>Manage in-app alerts, Windows tray balloons, and category subscriptions</p></div>
              <div style="display:flex; gap:6px;">
                <button class="btn ghost-sm" onclick="openNotificationsModal()">Open Inbox</button>
                <button class="btn ghost-sm" onclick="askResetSettings('notifications')">Reset Notifications</button>
              </div>
            </div>
            <div class="setting-row">
              <div class="setting-info"><strong>In-App Notifications</strong><span>Record unread alerts for updates, achievements, milestones, and backups</span></div>
              <button id="setNotifEnabledBtn" class="btn ghost-sm" onclick="toggleBoolSetting('notifEnabled')">ON</button>
            </div>
            <div class="setting-row">
              <div class="setting-info"><strong>Windows Tray Alerts</strong><span>Show native desktop balloon alerts while ChronoPlay is in tray</span></div>
              <button id="setNotifDesktopBtn" class="btn ghost-sm" onclick="toggleBoolSetting('notifDesktop')">Desktop: OFF</button>
            </div>
            <div class="setting-row" style="flex-direction:column; align-items:stretch; gap:8px;">
              <div class="setting-info"><strong>Notification Categories</strong><span>Choose which launcher events create notifications</span></div>
              <div style="display:flex; gap:6px; flex-wrap:wrap;">
                <button id="setNotifCatUpdates" class="btn ghost-sm" onclick="toggleNotifCategory('updates')">Updates</button>
                <button id="setNotifCatAch" class="btn ghost-sm" onclick="toggleNotifCategory('achievements')">Achievements</button>
                <button id="setNotifCatBackups" class="btn ghost-sm" onclick="toggleNotifCategory('backups')">Backups</button>
                <button id="setNotifCatLibrary" class="btn ghost-sm" onclick="toggleNotifCategory('library')">Library</button>
              </div>
            </div>
          </div>

          <!-- GENERAL & INPUT -->
          <div id="stab-general" class="settings-pane">
            <div class="settings-pane-head">
              <div><h3>General, Window &amp; Controller</h3><p>Startup behavior, window layout, gamepad navigation, and settings reset</p></div>
              <button class="btn ghost-sm" onclick="askResetSettings('general')">Reset General</button>
            </div>
            <div class="setting-row">
              <div class="setting-info"><strong>Launch on Windows Startup</strong><span>Start ChronoPlay automatically when you sign in to Windows</span></div>
              <button id="setStartupBtn" class="btn ghost-sm" onclick="toggleBoolSetting('runOnStartup')">OFF</button>
            </div>
            <div class="setting-row">
              <div class="setting-info"><strong>Minimize to System Tray</strong><span>Hide to Windows tray instead of exiting when closing window</span></div>
              <button id="setTrayBtn" class="btn ghost-sm" onclick="toggleBoolSetting('minimizeToTray')">OFF</button>
            </div>
            <div class="setting-row">
              <div class="setting-info"><strong>Auto-Optimize While Gaming (Low GPU)</strong><span>Pause animations, blur &amp; heavy redraws while playing to protect FPS</span></div>
              <button id="setPerfModeBtn" class="btn ghost-sm" onclick="toggleBoolSetting('performanceMode')">ON</button>
            </div>
            <div class="setting-row">
              <div class="setting-info"><strong>Auto-Hide Window When Game Launches</strong><span>Automatically minimize or hide ChronoPlay to tray when a game starts</span></div>
              <button id="setAutoMinBtn" class="btn ghost-sm" onclick="toggleBoolSetting('autoMinimizeOnLaunch')">OFF</button>
            </div>
            <div class="setting-row">
              <div class="setting-info"><strong>Confirm Before Removing Game</strong><span>Ask confirmation before removing a game or resetting data</span></div>
              <button id="setConfirmRemoveBtn" class="btn ghost-sm" onclick="toggleBoolSetting('confirmRemove')">ON</button>
            </div>
            <div class="setting-row">
              <div class="setting-info"><strong>Window Layout &amp; Size Persistence</strong><span>Restore saved bounds safely across connected monitors</span></div>
              <button class="btn ghost-sm" onclick="resetWindowLayout()">Reset Window Bounds</button>
            </div>
            <div class="setting-row" style="flex-direction:column; align-items:stretch; gap:8px;">
              <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; flex-wrap:wrap;">
                <div class="setting-info"><strong>Gamepad / Controller Navigation</strong><span>Navigate Home, Library, Details &amp; Modals via controller (auto-pauses while playing)</span></div>
                <div style="display:flex; gap:6px; align-items:center;">
                  <button id="setGamepadBtn" class="btn ghost-sm" onclick="toggleBoolSetting('gamepadEnabled')">ON</button>
                  <select id="setGamepadIndex" class="select-input" style="width:155px;" onchange="updateSetting('gamepadDeviceIndex', Number(this.value))">
                    <option value="-1">Any Controller</option>
                  </select>
                </div>
              </div>
              <div id="setGamepadStatus" style="font-size:11.5px; color:var(--dim);">No controller currently connected — press any button on a plugged controller to activate.</div>
              <div style="display:flex; gap:8px; flex-wrap:wrap; align-items:center; font-size:11.5px; color:var(--muted);">
                <span>Confirm:</span>
                <select id="setGpConfirm" class="select-input" style="width:105px;" onchange="updateGamepadMap('confirm', Number(this.value))">
                  <option value="0">A / Cross</option>
                  <option value="1">B / Circle</option>
                  <option value="2">X / Square</option>
                  <option value="3">Y / Triangle</option>
                </select>
                <span>Back:</span>
                <select id="setGpBack" class="select-input" style="width:105px;" onchange="updateGamepadMap('back', Number(this.value))">
                  <option value="1">B / Circle</option>
                  <option value="0">A / Cross</option>
                </select>
                <span>Launch:</span>
                <select id="setGpPlay" class="select-input" style="width:105px;" onchange="updateGamepadMap('play', Number(this.value))">
                  <option value="2">X / Square</option>
                  <option value="3">Y / Triangle</option>
                </select>
                <span>Search:</span>
                <select id="setGpSearch" class="select-input" style="width:105px;" onchange="updateGamepadMap('search', Number(this.value))">
                  <option value="3">Y / Triangle</option>
                  <option value="9">Menu / Start</option>
                </select>
              </div>
            </div>
            <div class="setting-row">
              <div class="setting-info"><strong>Reset All Customization Settings</strong><span>Restore default themes, layout, tracking, notifications, and input settings without removing games</span></div>
              <button class="btn danger" style="padding:6px 12px; font-size:12px;" onclick="askResetSettings('all')">Reset All Settings</button>
            </div>
          </div>

          <!-- DATA -->
          <div id="stab-data" class="settings-pane">
            <div class="setting-row">
              <div class="setting-info"><strong>Share Stats Card (HTML)</strong><span>Export a standalone frosted-glass HTML stats page to share with friends</span></div>
              <button class="btn primary" onclick="exportData('html')">Export HTML</button>
            </div>
            <div class="setting-row">
              <div class="setting-info"><strong>Backup Library (JSON)</strong><span>Export games, sessions, Quick Launch, notes, achievements &amp; settings</span></div>
              <button class="btn" onclick="exportData('json')">Backup JSON</button>
            </div>
            <div class="setting-row">
              <div class="setting-info"><strong>Export Sessions (CSV)</strong><span>Export session history as a CSV spreadsheet</span></div>
              <button class="btn" onclick="exportData('csv')">Export CSV</button>
            </div>
            <div class="setting-row">
              <div class="setting-info"><strong>Restore / Import Backup</strong><span>Merge games from JSON or replace current library</span></div>
              <div style="display:flex; gap:6px;">
                <button class="btn" onclick="importLibrary('merge')">Merge</button>
                <button class="btn danger" onclick="importLibrary('replace')">Replace</button>
              </div>
            </div>
            <div class="setting-row">
              <div class="setting-info"><strong>Reset All Library Data</strong><span>Remove all games, sessions &amp; Quick Launch pins</span></div>
              <button class="btn danger" onclick="askResetAll()">Reset Data</button>
            </div>
          </div>

          <!-- ABOUT -->
          <div id="stab-about" class="settings-pane">
            <div class="setting-row" style="flex-direction:column; align-items:flex-start; gap:8px;">
              <strong style="font-size:15px;">ChronoPlay PC — v2.7.0</strong>
              <span style="font-size:12.5px; color:var(--muted);">Portable frosted-glass PC game launcher with automatic playtime tracking, Quick Launch pinning, Config Vault backups, personal achievements, and game notes.</span>
              <div style="font-size:12px; color:var(--dim);">Update status: Running latest local build (v2.7.0)</div>
              <button class="btn ghost-sm" onclick="askOpenGithub()">Made by KingPlutoRequiem &rarr; GitHub</button>
            </div>
          </div>
        </div>
      </div>
    </div>
  </main>

  <!-- RIGHT TRACKER & ACTIVITY SIDEBAR (PERMANENTLY VISIBLE) -->
  <aside class="right-panel">
    <section id="nowCard" class="now-card">
      <div id="heroBg" class="now-bg"></div>
      <div class="now-content">
        <div id="statusPill" class="status-pill"><span class="dot"></span><span id="statusText">LAUNCHER READY</span></div>
        <div class="now-row">
          <div id="heroCoverWrap"><div class="now-cover">CP</div></div>
          <div style="min-width:0; flex:1;">
            <div id="activeTitle" class="now-title">Ready to Play</div>
            <div id="activeSub" class="now-sub">Select a game to launch</div>
          </div>
        </div>
        <div class="timer-row">
          <div class="timer" id="liveTimer">00:00:00</div>
          <div id="heroQuickPlay"></div>
        </div>
      </div>
    </section>

    <div class="panel-section-head">
      <span>Statistics</span>
      <button class="btn ghost-sm" style="padding:2px 8px; font-size:11px; text-transform:none; letter-spacing:0;" onclick="exportData('html')" title="Export shareable HTML stats card for friends">Share HTML</button>
    </div>
    <section class="stats-trio">
      <div class="kpi-mini">
        <div class="kpi-label">Total</div>
        <div class="kpi-val" id="kpiTotal">0.0h</div>
      </div>
      <div class="kpi-mini">
        <div class="kpi-label">Owned</div>
        <div class="kpi-val" id="kpiGames">0</div>
      </div>
      <div class="kpi-mini">
        <div class="kpi-label">Today</div>
        <div class="kpi-val" id="kpiToday" style="color:var(--green);">0 (0m)</div>
      </div>
    </section>

    <div id="perfCard" class="perf-widget">
      <div class="panel-section-head"><span>Live Hardware</span><span id="perfGpuName" style="font-size:11px; text-transform:none; letter-spacing:0; color:var(--dim); max-width:140px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;"></span></div>
      <div id="perfGrid" class="perf-grid">
        <div class="perf-cell"><div class="perf-k">CPU</div><div class="perf-v" id="perfCpu">0%</div></div>
        <div class="perf-cell"><div class="perf-k">GPU</div><div class="perf-v" id="perfGpu">—</div></div>
        <div class="perf-cell"><div class="perf-k">RAM</div><div class="perf-v" id="perfRam">0%</div></div>
        <div class="perf-cell" id="perfFpsCell" style="display:none;"><div class="perf-k">FPS</div><div class="perf-v" id="perfFps">—</div></div>
      </div>
    </div>

    <div class="panel-section-head"><span>Most Played</span></div>
    <div id="mostPlayedCard" class="most-played-card" onclick="openMostPlayedDetails()">
      <div class="mp-cover">CP</div>
      <div style="min-width:0; flex:1;">
        <div id="kpiTop" style="font-size:13px; font-weight:600; color:var(--text-strong); white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">—</div>
        <div id="kpiTopSub" style="font-size:11.5px; color:var(--muted);">No playtime yet</div>
      </div>
    </div>

    <div class="panel-section-head">
      <span>Weekly Activity</span>
      <span id="sessionCount">0 logs</span>
    </div>
    <div id="weekChart" class="chart-box"></div>

    <div class="panel-section-head"><span>Recent Activity</span></div>
    <div id="sessionList" class="scroll-area"></div>
  </aside>
</div>

<div id="toast" class="toast"><span id="toastMsg"></span><button id="toastUndoBtn" class="toast-undo" style="display:none;" onclick="undoLastAction()">Undo</button></div>

<!-- RIGHT-CLICK GAME CONTEXT MENU -->
<div id="gameContextMenu" class="ctx-menu" onclick="event.stopPropagation()"></div>

<!-- DRAG & DROP .EXE OVERLAY -->
<div id="dropOverlay" class="drop-overlay">
  <div class="drop-box">
    <div style="font-size:28px; margin-bottom:6px;">&#128229;</div>
    <strong style="font-size:16px;">Drop .EXE to Add Game</strong>
    <div style="font-size:12px; color:var(--muted); margin-top:4px;">Release executable files to add them straight to ChronoPlay</div>
  </div>
</div>

<!-- ADD / EDIT GAME MODAL -->
<div id="modalBackdrop" class="modal-backdrop">
  <div class="modal" style="max-width:540px;">
    <h3 id="modalHeading" style="font-size:16px;">Add Game to Launcher</h3>
    <div id="modalMissingWarn" style="display:none; font-size:12px; color:#fecaca; background:rgba(239,68,68,0.16); border:1px solid rgba(248,113,113,0.4); border-radius:9px; padding:8px 10px;">
      Executable file was not found at the saved path. Click <strong>Browse...</strong> to locate the missing .exe.
    </div>

    <div class="field-label">Executable Path (for Launcher)</div>
    <div class="input-row">
      <input id="inpPath" placeholder="C:\Games\Game\game.exe (or steam://rungameid/...)" />
      <button class="btn" onclick="browseExe()" style="flex-shrink:0;">Browse...</button>
    </div>

    <div class="field-label">Custom Launch Arguments (optional)</div>
    <input id="inpArgs" placeholder="e.g., -dx11 -novid --fullscreen" />

    <div class="modal-two-col">
      <div>
        <div class="field-label" style="margin-bottom:5px;">Game Title</div>
        <div class="input-row">
          <input id="inpTitle" placeholder="e.g., Red Dead Redemption 2" />
          <button id="btnModalSearchIgdb" class="btn ghost-sm" onclick="searchIgdbFromModal()" style="flex-shrink:0;" title="Search IGDB database to verify metadata">IGDB</button>
        </div>
      </div>
      <div>
        <div class="field-label" style="margin-bottom:5px;">Process Name (.exe)</div>
        <input id="inpExe" placeholder="e.g., rdr2.exe" />
      </div>
    </div>

    <div class="field-label">Genre</div>
    <input id="inpGenre" list="genreList" placeholder="e.g., Action, RPG, Shooter" />
    <datalist id="genreList">
      <option value="Action"></option>
      <option value="Adventure"></option>
      <option value="RPG"></option>
      <option value="Shooter"></option>
      <option value="Strategy"></option>
      <option value="Simulation"></option>
      <option value="Indie"></option>
      <option value="Racing"></option>
      <option value="Sports"></option>
      <option value="Puzzle"></option>
    </datalist>

    <div class="modal-two-col">
      <div>
        <div class="field-label" style="margin-bottom:5px;">Completion Status</div>
        <select id="inpStatus" class="select-input">
          <option value="Unset">Not Set</option>
          <option value="Backlog">Backlog</option>
          <option value="Playing">Playing</option>
          <option value="On Hold">On Hold</option>
          <option value="Completed">Completed</option>
          <option value="Dropped">Dropped</option>
        </select>
      </div>
      <div>
        <div class="field-label" style="margin-bottom:5px;">Custom Tags (comma-separated)</div>
        <input id="inpTags" placeholder="e.g., Co-op, Soulslike, Modded" />
      </div>
    </div>

    <div class="field-label">Cover Art URL or Local Image</div>
    <div class="input-row" style="align-items:center;">
      <img id="coverPreview" class="media-preview" style="display:none;" />
      <input id="inpLogo" placeholder="https://... or browse local image" oninput="markModalCustomArt('logo'); updateMediaPreviews()" />
      <button class="btn ghost-sm" onclick="browseImage('cover')" style="flex-shrink:0;">Browse</button>
      <button id="btnModalArtPicker" class="btn ghost-sm" onclick="openArtworkFromModal()" style="flex-shrink:0; display:none;" title="Browse SteamGridDB grids, covers, heroes, logos & icons">Artwork</button>
      <button class="btn ghost-sm" onclick="autoFetchCover()" style="flex-shrink:0;" title="Quick fetch cover & metadata">Fetch</button>
    </div>

    <div class="field-label">Details Hero Banner URL (wide artwork)</div>
    <div class="input-row" style="align-items:center;">
      <img id="bannerPreview" class="media-preview" style="display:none;" />
      <input id="inpBanner" placeholder="Optional wide hero banner (library_hero / screenshot)" oninput="markModalCustomArt('banner'); updateMediaPreviews()" />
      <button class="btn ghost-sm" onclick="browseImage('banner')" style="flex-shrink:0;">Browse</button>
    </div>

    <div class="field-label">Game Icon / Poster URL or Local Image</div>
    <div class="input-row" style="align-items:center;">
      <img id="iconPreview" class="media-preview icon-prev" style="display:none;" />
      <input id="inpIcon" placeholder="Optional icon or poster (.png, .ico, URL)" oninput="markModalCustomArt('icon'); updateMediaPreviews()" />
      <button class="btn ghost-sm" onclick="browseImage('icon')" style="flex-shrink:0;">Browse</button>
    </div>

    <div class="field-label">Categories / Collections</div>
    <div id="modalCollections" class="chip-grid"></div>
    <div class="input-row">
      <input id="inpNewCat" placeholder="Create new category (e.g., Soulslike, Co-Op)..." onkeydown="if(event.key==='Enter'){event.preventDefault();addInlineCategory();}" />
      <button class="btn ghost-sm" onclick="addInlineCategory()" style="flex-shrink:0;">+ Add</button>
    </div>

    <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; margin-top:6px;">
      <button id="modalDeleteBtn" class="btn danger" style="display:none;" onclick="deleteFromEditModal()">Delete Game</button>
      <div style="display:flex; gap:8px; margin-left:auto;">
        <button class="btn" onclick="closeModal()">Cancel</button>
        <button class="btn primary" onclick="saveNewGame()">Save Game</button>
      </div>
    </div>
  </div>
</div>

<!-- AUTO-SCAN RESULTS & MANUAL FALLBACK MODAL -->
<div id="scanBackdrop" class="modal-backdrop">
  <div class="modal" style="max-width:560px;">
    <div style="display:flex; justify-content:space-between; align-items:center;">
      <h3 style="font-size:16px;">PC Game Scanner</h3>
      <button class="btn ghost-sm" onclick="runAutoScan()">&#128269; Re-Scan Now</button>
    </div>
    <p id="scanSummary" style="font-size:12.5px; color:var(--muted);"></p>
    <div class="field-label">Custom Game Folders (in addition to Steam, Epic, GOG, Xbox)</div>
    <div id="scanFoldersList" style="display:flex; flex-direction:column; gap:5px;"></div>
    <div>
      <button class="btn ghost-sm" onclick="addCustomScanFolder()">+ Add Custom Game Folder</button>
    </div>
    <div class="field-label">Folders Needing Executable Selection</div>
    <div id="scanManualList" style="display:flex; flex-direction:column; gap:10px;"></div>
    <div id="scanNeedsMatchWrap" style="display:none; flex-direction:column; gap:8px;">
      <div class="field-label">Games Needing Manual Metadata Match</div>
      <div id="scanNeedsMatchList" style="display:flex; flex-direction:column; gap:6px;"></div>
    </div>
    <div style="display:flex; justify-content:flex-end; margin-top:6px;">
      <button class="btn primary" onclick="document.getElementById('scanBackdrop').style.display='none'">Done</button>
    </div>
  </div>
</div>

<!-- SAVE & CONFIG BACKUP MANAGER MODAL -->
<div id="vaultBackdrop" class="modal-backdrop">
  <div class="modal" style="max-width:560px;">
    <h3 id="vaultTitle" style="font-size:16px;">Save &amp; Config Backup Manager</h3>
    <p style="font-size:12px; color:var(--muted);">Link game save folders, graphics .ini/.cfg presets, or controller profiles to maintain timestamped backup history inside ChronoPlay.</p>
    <div id="vaultLastBackup" style="font-size:11.5px; color:var(--green);"></div>

    <div class="field-label">Linked Save Folders &amp; Config Files</div>
    <div id="vaultPathList" style="display:flex; flex-direction:column; gap:6px;"></div>

    <div style="display:flex; gap:8px;">
      <button class="btn" style="flex:1;" onclick="addVaultTarget('file')">+ Link File</button>
      <button class="btn" style="flex:1;" onclick="addVaultTarget('folder')">+ Link Save Folder</button>
    </div>

    <div class="field-label" style="margin-top:4px;">Create New Backup Snapshot</div>
    <div class="input-row">
      <input id="vaultBackupLabel" placeholder="Optional label (e.g., Before Final Boss, Clean Mod Setup)..." />
      <button class="btn primary" style="flex-shrink:0;" onclick="runVaultAction('backup')">&#8679; Backup Now</button>
    </div>

    <div class="field-label" style="margin-top:4px;">Backup History</div>
    <div id="vaultHistoryList" style="display:flex; flex-direction:column; gap:6px; max-height:190px; overflow-y:auto;"></div>

    <div style="display:flex; justify-content:space-between; align-items:center; margin-top:4px;">
      <button class="btn ghost-sm" onclick="runVaultAction('restore')">Restore Latest</button>
      <button class="btn ghost-sm" onclick="document.getElementById('vaultBackdrop').style.display='none'">Close</button>
    </div>
  </div>
</div>

<!-- DUPLICATE GAMES MODAL -->
<div id="dupBackdrop" class="modal-backdrop">
  <div class="modal" style="max-width:560px;">
    <h3 style="font-size:16px;">Duplicate Game Detection</h3>
    <p style="font-size:12.5px; color:var(--muted);">Merge duplicate entries into one game while keeping combined playtime, sessions, mods, and notes.</p>
    <div id="dupList" style="display:flex; flex-direction:column; gap:10px; max-height:360px; overflow-y:auto;"></div>
    <div style="display:flex; justify-content:flex-end; margin-top:6px;">
      <button class="btn primary" onclick="document.getElementById('dupBackdrop').style.display='none'">Done</button>
    </div>
  </div>
</div>

<!-- REUSABLE CONFIRMATION MODAL -->
<div id="deleteBackdrop" class="modal-backdrop">
  <div class="modal" style="max-width:420px;">
    <h3 id="confirmModalTitle" style="font-size:16px; color:var(--red);">Remove Game</h3>
    <p id="deleteConfirmText" style="font-size:13px; color:var(--muted); line-height:1.45;"></p>
    <p id="confirmSubText" style="font-size:11.5px; color:var(--dim);">Your actual game installation files on disk will not be affected.</p>
    <div style="display:flex; gap:8px; justify-content:flex-end; margin-top:6px;">
      <button class="btn" onclick="closeDeleteModal()">Cancel</button>
      <button id="confirmDeleteBtn" class="btn danger" onclick="runConfirmAction()">Remove</button>
    </div>
  </div>
</div>

<!-- OPEN EXTERNAL GITHUB LINK MODAL -->
<div id="linkBackdrop" class="modal-backdrop">
  <div class="modal" style="max-width:420px;">
    <h3 style="font-size:16px;">Open Browser</h3>
    <p style="font-size:13px; color:var(--muted); line-height:1.45;">
      Open <strong>https://github.com/KingPlutoRequiem</strong> in your default web browser?
    </p>
    <div style="display:flex; gap:8px; justify-content:flex-end; margin-top:6px;">
      <button class="btn" onclick="closeLinkModal()">Cancel</button>
      <button class="btn primary" onclick="confirmOpenGithub()">Open Browser</button>
    </div>
  </div>
</div>

<!-- IGDB METADATA SEARCH & SELECTION MODAL -->
<div id="metaSearchBackdrop" class="modal-backdrop">
  <div class="modal" style="max-width:780px; width:94vw;">
    <div style="display:flex; justify-content:space-between; align-items:center; gap:8px;">
      <div>
        <h3 style="font-size:16px;">Identify &amp; Match Game Metadata (IGDB)</h3>
        <div id="metaSearchSub" style="font-size:12px; color:var(--muted);">Search IGDB and preview metadata before applying</div>
      </div>
      <button class="btn ghost-sm" onclick="closeMetadataSearchModal()">Close</button>
    </div>
    <div class="input-row">
      <input id="metaSearchInput" placeholder="Search IGDB by game title..." onkeydown="if(event.key==='Enter'){event.preventDefault();runMetadataSearch(false);}" />
      <button class="btn primary" style="flex-shrink:0;" onclick="runMetadataSearch(false)">Search</button>
      <button class="btn ghost-sm" style="flex-shrink:0;" onclick="runMetadataSearch(true)" title="Bypass local cache and query IGDB directly">Fresh</button>
    </div>
    <div id="metaSearchError" style="display:none; font-size:12px; color:var(--amber); padding:6px 9px; border-radius:var(--r-sm); background:rgba(245,158,11,0.1); border:1px solid rgba(245,158,11,0.3);"></div>
    <div class="meta-search-shell">
      <div id="metaSearchList" class="meta-res-list"></div>
      <div id="metaPreviewPane" class="meta-preview-pane">
        <span style="font-size:12.5px; color:var(--dim);">Select a search result on the left to inspect its metadata.</span>
      </div>
    </div>
    <div style="display:flex; justify-content:space-between; align-items:center; gap:10px; flex-wrap:wrap; border-top:1px solid var(--border-glass); padding-top:8px;">
      <div style="display:flex; gap:12px; flex-wrap:wrap; font-size:12px; color:var(--muted);">
        <label style="display:flex; align-items:center; gap:5px; cursor:pointer;"><input type="checkbox" id="chkMetaApplyArt" checked style="width:auto;" /> Fetch SteamGridDB / IGDB artwork if slot is empty</label>
        <label style="display:flex; align-items:center; gap:5px; cursor:pointer;"><input type="checkbox" id="chkMetaReplaceTitle" style="width:auto;" /> Update library title to official name</label>
      </div>
      <div style="display:flex; gap:8px; margin-left:auto;">
        <button class="btn" onclick="closeMetadataSearchModal()">Cancel</button>
        <button id="btnMetaApply" class="btn primary" onclick="applySelectedMetadata()" disabled>Apply Metadata</button>
      </div>
    </div>
  </div>
</div>

<!-- STEAMGRIDDB ARTWORK PICKER MODAL -->
<div id="artworkBackdrop" class="modal-backdrop">
  <div class="modal" style="max-width:820px; width:94vw;">
    <div style="display:flex; justify-content:space-between; align-items:center; gap:8px;">
      <div>
        <h3 style="font-size:16px;">Choose Artwork (SteamGridDB)</h3>
        <div id="artModalSub" style="font-size:12px; color:var(--muted);">Preview and apply grids, covers, heroes, logos, and icons</div>
      </div>
      <button class="btn ghost-sm" onclick="closeArtworkModal()">Close</button>
    </div>
    <div class="input-row" style="flex-wrap:wrap;">
      <input id="artSearchInput" style="flex:1; min-width:180px;" placeholder="Search SteamGridDB game..." onkeydown="if(event.key==='Enter'){event.preventDefault();runArtworkSearch(true);}" />
      <select id="artGameMatchSelect" class="select-input" style="max-width:220px;" onchange="onArtworkGameChange(this.value)"></select>
      <select id="artStyleFilter" class="select-input" style="width:130px;" onchange="renderArtworkGrid()">
        <option value="all">All Styles</option>
        <option value="alternate">Alternate</option>
        <option value="blurred">Blurred</option>
        <option value="material">Material</option>
        <option value="no_logo">No Logo</option>
        <option value="white_logo">White Logo</option>
      </select>
      <select id="artOrientFilter" class="select-input" style="width:125px;" onchange="renderArtworkGrid()">
        <option value="all">Any Aspect</option>
        <option value="landscape">Landscape</option>
        <option value="portrait">Portrait</option>
        <option value="square">Square</option>
      </select>
      <button class="btn primary" style="flex-shrink:0;" onclick="runArtworkSearch(true)">Search</button>
    </div>
    <div class="art-tabs">
      <button class="art-tab-btn active" data-art-tab="grid" onclick="setArtworkTab('grid')">Grid Covers</button>
      <button class="art-tab-btn" data-art-tab="vertical_cover" onclick="setArtworkTab('vertical_cover')">Vertical Covers</button>
      <button class="art-tab-btn" data-art-tab="hero" onclick="setArtworkTab('hero')">Hero Banners</button>
      <button class="art-tab-btn" data-art-tab="logo" onclick="setArtworkTab('logo')">Logos</button>
      <button class="art-tab-btn" data-art-tab="icon" onclick="setArtworkTab('icon')">Icons</button>
    </div>
    <div id="artModalError" style="display:none; font-size:12px; color:var(--amber); padding:6px 9px; border-radius:var(--r-sm); background:rgba(245,158,11,0.1); border:1px solid rgba(245,158,11,0.3);"></div>
    <div id="artGrid" class="art-grid"></div>
    <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; border-top:1px solid var(--border-glass); padding-top:8px;">
      <div id="artSelectionInfo" style="font-size:12px; color:var(--muted);">Select an artwork item to preview &amp; apply.</div>
      <div style="display:flex; gap:8px;">
        <button class="btn" onclick="closeArtworkModal()">Cancel</button>
        <button id="btnArtApply" class="btn primary" onclick="applySelectedArtwork()" disabled>Apply Artwork</button>
      </div>
    </div>
  </div>
</div>

<!-- SCREENSHOT LIGHTBOX MODAL -->
<div id="shotLightboxBackdrop" class="modal-backdrop" onclick="if(event.target===this)this.style.display='none'">
  <div class="modal" style="max-width:880px; width:94vw; padding:10px;">
    <div style="display:flex; justify-content:space-between; align-items:center;">
      <span style="font-size:12.5px; color:var(--muted); font-weight:600;">Screenshot Preview</span>
      <button class="btn ghost-sm" onclick="document.getElementById('shotLightboxBackdrop').style.display='none'">Close</button>
    </div>
    <img id="shotLightboxImg" style="width:100%; max-height:74vh; object-fit:contain; border-radius:var(--r-sm); background:#000;" />
  </div>
</div>

<!-- SESSION DETAIL MODAL -->
<div id="sessionDetailBackdrop" class="modal-backdrop" onclick="if(event.target===this)this.style.display='none'">
  <div class="modal" style="max-width:460px;">
    <div style="display:flex; justify-content:space-between; align-items:center;">
      <h3 style="font-size:15px;">Session Details</h3>
      <button class="btn ghost-sm" onclick="document.getElementById('sessionDetailBackdrop').style.display='none'">Close</button>
    </div>
    <div id="sessionDetailBody" style="display:flex; flex-direction:column; gap:8px;"></div>
  </div>
</div>

<!-- HOME PERSONALIZATION MODAL -->
<div id="homeCustomizeBackdrop" class="modal-backdrop" onclick="if(event.target===this)closeHomeCustomizeModal()">
  <div class="modal" style="max-width:520px;">
    <div style="display:flex; justify-content:space-between; align-items:center;">
      <h3 style="font-size:15.5px;">Personalize Home Page</h3>
      <button class="btn ghost-sm" onclick="closeHomeCustomizeModal()">Close</button>
    </div>
    <div>
      <div class="field-label" style="margin-bottom:5px;">Featured Game Override</div>
      <select id="homeFeatSelect" class="select-input"></select>
    </div>
    <div>
      <div class="field-label" style="margin-bottom:5px;">Quick Launch Strip on Hero</div>
      <label style="display:flex; align-items:center; gap:7px; font-size:12.5px; cursor:pointer; color:var(--text);">
        <input type="checkbox" id="chkHomeShowQl" style="width:auto;" /> Show Quick Launch strip inside Hero
      </label>
    </div>
    <div>
      <div class="field-label" style="margin-bottom:6px;">Sections Order &amp; Visibility</div>
      <div id="homeSectionOrderList" style="display:flex; flex-direction:column; gap:6px;"></div>
    </div>
    <div class="modal-two-col" style="grid-template-columns:repeat(3,1fr);">
      <div>
        <div class="field-label" style="margin-bottom:4px;">Quick Launch Count</div>
        <input id="inpHomeQlLimit" type="number" min="2" max="10" />
      </div>
      <div>
        <div class="field-label" style="margin-bottom:4px;">Continue Count</div>
        <input id="inpHomeContLimit" type="number" min="2" max="8" />
      </div>
      <div>
        <div class="field-label" style="margin-bottom:4px;">Play Next Count</div>
        <input id="inpHomePnLimit" type="number" min="2" max="10" />
      </div>
    </div>
    <div style="display:flex; justify-content:space-between; align-items:center; margin-top:4px;">
      <button class="btn ghost-sm" onclick="resetHomePersonalization()">Reset Layout</button>
      <div style="display:flex; gap:8px;">
        <button class="btn" onclick="closeHomeCustomizeModal()">Cancel</button>
        <button class="btn primary" onclick="saveHomePersonalization()">Save Home Layout</button>
      </div>
    </div>
  </div>
</div>

<!-- REUSABLE HOME GAME PICKER MODAL (PLAY NEXT / QUICK LAUNCH / FEATURED) -->
<div id="homePickerBackdrop" class="modal-backdrop" onclick="if(event.target===this)closeHomePickerModal()">
  <div class="modal" style="max-width:480px;">
    <div style="display:flex; justify-content:space-between; align-items:center;">
      <h3 id="homePickerTitle" style="font-size:15.5px;">Select Games</h3>
      <button class="btn ghost-sm" onclick="closeHomePickerModal()">Done</button>
    </div>
    <input id="homePickerSearch" placeholder="Search your library..." oninput="renderHomePickerList()" />
    <div id="homePickerList" style="display:flex; flex-direction:column; gap:5px; max-height:330px; overflow-y:auto;"></div>
  </div>
</div>

<!-- SMART COLLECTION BUILDER MODAL -->
<div id="smartColBackdrop" class="modal-backdrop" onclick="if(event.target===this)closeSmartCollectionModal()">
  <div class="modal" style="max-width:600px;">
    <div style="display:flex; justify-content:space-between; align-items:center;">
      <h3 id="smartColModalTitle" style="font-size:15.5px;">New Smart Collection</h3>
      <button class="btn ghost-sm" onclick="closeSmartCollectionModal()">&#10005;</button>
    </div>
    <div class="modal-two-col">
      <div>
        <div class="field-label" style="margin-bottom:4px;">Collection Name</div>
        <input id="smartColName" placeholder="e.g., Unplayed RPGs" oninput="updateSmartColPreview()" />
      </div>
      <div>
        <div class="field-label" style="margin-bottom:4px;">Rule Match Logic &amp; Badge Icon</div>
        <div style="display:flex; gap:6px;">
          <select id="smartColLogic" class="select-input" onchange="updateSmartColPreview()">
            <option value="AND">Match ALL rules (AND)</option>
            <option value="OR">Match ANY rule (OR)</option>
          </select>
          <input id="smartColIcon" style="width:74px;" placeholder="Icon" value="⚡" />
        </div>
      </div>
    </div>
    <div style="display:flex; justify-content:space-between; align-items:center;">
      <span class="field-label">Filter Rules</span>
      <button class="btn ghost-sm" onclick="addSmartRuleRow()">+ Add Rule</button>
    </div>
    <div id="smartRulesList" style="display:flex; flex-direction:column; gap:6px; max-height:220px; overflow-y:auto;"></div>
    <div style="display:flex; justify-content:space-between; align-items:center; padding-top:4px; border-top:1px solid var(--border-glass);">
      <span id="smartColPreviewCount" style="font-size:12px; color:var(--accent);">Matches: 0 games</span>
      <div style="display:flex; gap:8px;">
        <button id="btnDeleteSmartCol" class="btn danger" style="display:none; padding:6px 10px; font-size:12px;" onclick="deleteCurrentSmartCollection()">Delete</button>
        <button class="btn" onclick="closeSmartCollectionModal()">Cancel</button>
        <button class="btn primary" onclick="saveSmartCollection()">Save Smart Collection</button>
      </div>
    </div>
  </div>
</div>

<!-- ADVANCED SEARCH OVERLAY (Ctrl+K / Ctrl+Shift+F) -->
<div id="advSearchBackdrop" class="modal-backdrop" onclick="if(event.target===this)closeAdvancedSearch()">
  <div class="modal" style="max-width:680px; gap:10px;">
    <div style="display:flex; gap:8px; align-items:center;">
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="var(--accent)" stroke-width="2" stroke-linecap="round"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
      <input id="advSearchInput" placeholder="Search titles, genres, devs, tags, notes, platforms, install paths..." oninput="renderAdvancedSearchResults()" style="flex:1;" />
      <button class="btn ghost-sm" onclick="resetAdvFilters()">Reset</button>
      <button class="btn ghost-sm" onclick="closeAdvancedSearch()">Esc</button>
    </div>
    <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(130px, 1fr)); gap:6px;">
      <select id="advGenre" class="select-input" onchange="renderAdvancedSearchResults()"><option value="all">Any Genre</option></select>
      <select id="advStatus" class="select-input" onchange="renderAdvancedSearchResults()">
        <option value="all">Any Install/Flag</option>
        <option value="installed">Installed</option>
        <option value="uninstalled">Missing / Uninstalled</option>
        <option value="favorite">Favorites</option>
        <option value="backlog">Play Next Queue</option>
        <option value="updates">Updates Available</option>
      </select>
      <select id="advCompletion" class="select-input" onchange="renderAdvancedSearchResults()">
        <option value="all">Any Completion</option>
        <option value="Backlog">Backlog</option>
        <option value="Playing">Playing</option>
        <option value="On Hold">On Hold</option>
        <option value="Completed">Completed</option>
        <option value="Dropped">Dropped</option>
      </select>
      <select id="advPlaytime" class="select-input" onchange="renderAdvancedSearchResults()">
        <option value="all">Any Playtime</option>
        <option value="0">Unplayed (0h)</option>
        <option value="lt2">&lt; 2 hours</option>
        <option value="2to10">2 – 10 hours</option>
        <option value="gt10">10+ hours</option>
        <option value="gt50">50+ hours</option>
      </select>
      <select id="advLauncher" class="select-input" onchange="renderAdvancedSearchResults()">
        <option value="all">Any Launcher</option>
        <option value="Steam">Steam</option>
        <option value="Epic">Epic</option>
        <option value="GOG">GOG</option>
        <option value="Xbox">Xbox</option>
        <option value="Manual">Manual / Local</option>
      </select>
      <select id="advCollection" class="select-input" onchange="renderAdvancedSearchResults()"><option value="all">Any Collection</option></select>
    </div>
    <div id="advSearchCount" style="font-size:11.5px; color:var(--dim);">0 matches</div>
    <div id="advSearchResults" class="adv-search-list"></div>
  </div>
</div>

<!-- NOTIFICATION CENTER MODAL -->
<div id="notifBackdrop" class="modal-backdrop" onclick="if(event.target===this)closeNotificationsModal()">
  <div class="modal" style="max-width:540px;">
    <div style="display:flex; justify-content:space-between; align-items:center;">
      <h3 style="font-size:15.5px;">Notifications</h3>
      <div style="display:flex; gap:6px;">
        <button class="btn ghost-sm" onclick="markAllNotificationsRead()">Mark All Read</button>
        <button class="btn ghost-sm" onclick="clearAllNotifications()">Clear</button>
        <button class="btn ghost-sm" onclick="closeNotificationsModal()">&#10005;</button>
      </div>
    </div>
    <div id="notifList" style="display:flex; flex-direction:column; gap:6px; max-height:380px; overflow-y:auto;"></div>
  </div>
</div>

<!-- EXPORT GAMING IDENTITY CARD STUDIO MODAL -->
<div id="profExportBackdrop" class="modal-backdrop" onclick="if(event.target===this)closeProfileExportModal()">
  <div class="modal" style="max-width:1120px; width:96vw; max-height:92vh; gap:12px;">
    <div style="display:flex; justify-content:space-between; align-items:center; gap:10px; flex-wrap:wrap;">
      <div>
        <h3 style="font-size:15.5px; margin:0;">Export Gaming Profile Card</h3>
        <span id="profExportResReadout" style="font-size:11.5px; color:var(--dim);">1200 &times; 675 px (Discord Wide)</span>
      </div>
      <div style="display:flex; gap:7px; flex-wrap:wrap; align-items:center;">
        <button class="btn ghost-sm" onclick="resetProfileExportPrefs()">Reset Default</button>
        <button class="btn ghost-sm" onclick="exportProfileHtml()">Export HTML</button>
        <button class="btn primary" onclick="exportProfilePng()">Export High-Res PNG</button>
        <button class="btn ghost-sm" onclick="closeProfileExportModal()">&#10005;</button>
      </div>
    </div>
    <div style="display:grid; grid-template-columns:minmax(380px, 1.35fr) minmax(300px, 0.95fr); gap:14px; min-height:0; flex:1; overflow:hidden;">
      <!-- LEFT: LIVE PREVIEW CANVAS -->
      <div style="display:flex; flex-direction:column; gap:8px; min-width:0; min-height:0;">
        <div style="flex:1; min-height:320px; max-height:70vh; display:flex; align-items:center; justify-content:center; padding:12px; border-radius:var(--r-md); border:1px solid var(--border-glass); background:repeating-conic-gradient(rgba(255,255,255,0.03) 0% 25%, rgba(0,0,0,0.22) 0% 50%) 50% / 18px 18px; overflow:hidden;">
          <canvas id="profExportPreviewCanvas" style="max-width:100%; max-height:100%; object-fit:contain; border-radius:6px; box-shadow:0 10px 28px rgba(0,0,0,0.45);"></canvas>
        </div>
        <div style="font-size:11.5px; color:var(--dim); text-align:center;">
          Live preview matches the final exported PNG exactly — artwork, typography, stats, achievements, and progression.
        </div>
      </div>
      <!-- RIGHT: CARD CUSTOMIZATION CONTROLS -->
      <div id="profExportControls" style="overflow-y:auto; padding-right:4px; display:flex; flex-direction:column; gap:10px; max-height:72vh;"></div>
    </div>
  </div>
</div>

<div id="gpBanner" class="gp-banner">
  <span id="gpBannerText">Controller Connected — D-Pad: Move · A: Open · X: Play · B: Back · Y: Search</span>
</div>

<script>
let appState = { data: { games: [], sessions: [], collections: [], quickLaunch: [], theme: 'indigo', settings: {} }, live: {} };
let selectedCollection = 'ALL';
let currentSort = 'recent';
let defaultSortApplied = false;
let selectedGameId = null;
let modalSelectedCols = [];
let activeVaultGameId = null;
let editingGameId = null;
let pendingConfirmAction = null;
let currentMostPlayedId = null;
let selectedIds = new Set();
let lastFilteredIds = [];
let cardClickTimer = null;
let ctxTargetGameId = null;
let draggedQlId = null;
let selectModeActive = false;
let activeNoteTab = 'general';
let timelineRange = '7d';
let toastTimer = null;

function showToast(msg, canUndo = false) {
  const t = document.getElementById('toast');
  const m = document.getElementById('toastMsg');
  const u = document.getElementById('toastUndoBtn');
  m.textContent = msg;
  const showUndo = Boolean(canUndo && appState.undoAvailable);
  u.style.display = showUndo ? 'inline-flex' : 'none';
  t.classList.toggle('has-undo', showUndo);
  t.classList.add('show');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => t.classList.remove('show'), showUndo ? 5200 : 3400);
}

function esc(str) {
  return String(str ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function fmtHMS(sec) {
  sec = Math.max(0, Math.floor(sec || 0));
  const h = String(Math.floor(sec / 3600)).padStart(2, '0');
  const m = String(Math.floor((sec % 3600) / 60)).padStart(2, '0');
  const s = String(sec % 60).padStart(2, '0');
  return `${h}:${m}:${s}`;
}
function fmtHours(sec) {
  return ((sec || 0) / 3600).toFixed(1) + 'h';
}
function fmtHumanDur(sec) {
  sec = Math.max(0, Math.floor(sec || 0));
  const h = Math.floor(sec / 3600);
  const m = Math.floor((sec % 3600) / 60);
  if (h > 0) return `${h}h ${m}m`;
  if (m > 0) return `${m}m`;
  return `${sec}s`;
}
function fmtLastPlayed(ts, isRunning) {
  if (isRunning) return 'Playing now';
  if (!ts) return 'Unplayed';
  const d = new Date(ts);
  if (isNaN(d.getTime())) return 'Unplayed';
  const now = new Date();
  if (d.toDateString() === now.toDateString()) return 'Today';
  return d.toLocaleDateString(undefined, { month: 'short', day: 'numeric' });
}

function getSettings() {
  return Object.assign({
    accentColor: '',
    customBg: '',
    bgBlur: 18,
    bgDim: 0.45,
    uiDensity: 'comfortable',
    borderIntensity: 'default',
    animationLevel: 'full',
    cardStyle: 'rounded',
    cardSize: 'auto',
    cardShowPlaytime: true,
    cardShowGenre: true,
    cardShowStatus: true,
    cardShowFav: true,
    cardShowUpdates: true,
    showShelves: true,
    quickShortcuts: true,
    confirmRemove: true,
    viewMode: 'grid',
    autoFetchMeta: true,
    enableIgdbMeta: true,
    enableSgdbArt: true,
    defaultSort: 'recent',
    defaultFilter: 'all',
    trackingEnabled: true,
    minSessionSeconds: 5,
    defaultLaunchArgs: '',
    runOnStartup: false,
    minimizeToTray: false,
    performanceMode: true,
    autoMinimizeOnLaunch: false,
    offlineMode: false,
    showPerfMonitor: false,
    uiStyle: 'desktop',
    fontFamily: 'system',
    importedFonts: [],
    compactMode: false,
    autoCheckUpdates: false,
    updateCheckHours: 24,
    notifEnabled: true,
    notifDesktop: false,
    notifCategories: { updates: true, achievements: true, milestones: true, backups: true, library: true },
    gamepadEnabled: true,
    gamepadDeviceIndex: -1,
    gamepadMappings: { confirm: 0, back: 1, play: 2, search: 3, prevTab: 4, nextTab: 5, menu: 9 },
    enablePerfIntegration: false,
    perfIncludeRtss: false,
    recExcludedGames: [],
    recDismissedGames: [],
    xpEnabled: true,
    xpPerMinute: 1,
    levelBaseXp: 100,
    streakMinMinutes: 5,
    masteryThresholds: { bronze: 1, silver: 10, gold: 25, platinum: 50, diamond: 100 },
    homePrefs: {
      featuredGameId: '',
      hiddenSections: [],
      sectionOrder: ['library_random', 'continue_playing', 'play_next', 'gaming_activity'],
      limits: { quickLaunch: 6, continuePlaying: 4, playNext: 5 }
    }
  }, (appState.data && appState.data.settings) || {});
}

const FONT_PRESETS = [
  { id: 'system', label: 'System Default (Segoe UI)', stack: '"Segoe UI Variable Text", "Segoe UI", -apple-system, BlinkMacSystemFont, system-ui, sans-serif' },
  { id: 'inter', label: 'Inter', stack: '"Inter", "Segoe UI Variable Text", Arial, sans-serif' },
  { id: 'roboto', label: 'Roboto', stack: '"Roboto", "Segoe UI", Arial, sans-serif' },
  { id: 'calibri', label: 'Calibri', stack: '"Calibri", "Segoe UI", sans-serif' },
  { id: 'aptos', label: 'Aptos', stack: '"Aptos", Arial, "Helvetica Neue", sans-serif' },
  { id: 'consolas', label: 'Cascadia Mono (Monospace)', stack: '"Cascadia Mono", "Consolas", ui-monospace, monospace' },
  { id: 'georgia', label: 'Georgia (Serif)', stack: '"Georgia", "Cambria", serif' },
];

function applyFontUI(s) {
  const sel = s.fontFamily || 'system';
  let styleTag = document.getElementById('customFontStyle');
  if (!styleTag) {
    styleTag = document.createElement('style');
    styleTag.id = 'customFontStyle';
    document.head.appendChild(styleTag);
  }
  if (sel.startsWith('custom:')) {
    const file = sel.slice(7);
    styleTag.textContent = `@font-face { font-family: 'ChronoCustomFont'; src: url('/fonts/${encodeURIComponent(file)}'); font-display: swap; }`;
    document.documentElement.style.setProperty('--font-ui', `'ChronoCustomFont', "Segoe UI Variable Text", "Segoe UI", sans-serif`);
  } else {
    styleTag.textContent = '';
    const preset = FONT_PRESETS.find(f => f.id === sel) || FONT_PRESETS[0];
    document.documentElement.style.setProperty('--font-ui', preset.stack);
  }
}

function applyThemeUI(themeName) {
  const s = getSettings();
  const activeTheme = themeName || 'indigo';
  document.documentElement.style.background = activeTheme === 'transparent' ? 'transparent' : '';
  document.body.setAttribute('data-theme', activeTheme);
  document.body.setAttribute('data-ui', s.uiStyle || 'desktop');
  document.body.setAttribute('data-card-style', s.cardStyle || 'rounded');
  document.body.setAttribute('data-card-size', s.cardSize || 'auto');
  document.body.setAttribute('data-density', s.uiDensity || 'comfortable');
  document.body.setAttribute('data-borders', s.borderIntensity || 'default');
  document.body.setAttribute('data-anim', s.animationLevel || 'full');
  applyFontUI(s);

  if (s.accentColor) {
    document.body.style.setProperty('--accent', s.accentColor);
    document.body.style.setProperty('--accent-2', s.accentColor);
  } else {
    document.body.style.removeProperty('--accent');
    document.body.style.removeProperty('--accent-2');
  }

  const bgLayer = document.getElementById('customBgLayer');
  const bgDim = document.getElementById('customBgDim');
  if (s.customBg) {
    bgLayer.style.backgroundImage = `url('${s.customBg}')`;
    bgLayer.style.opacity = '1';
    bgLayer.style.filter = `blur(${s.bgBlur ?? 18}px)`;
    bgDim.style.opacity = String(s.bgDim ?? 0.45);
  } else {
    bgLayer.style.backgroundImage = 'none';
    bgLayer.style.opacity = '0';
    bgDim.style.opacity = '0';
  }

  document.querySelectorAll('.theme-dot').forEach(el => {
    el.classList.toggle('active', el.dataset.t === (themeName || 'indigo'));
  });
}

function previewBgStyle() {
  const blur = document.getElementById('setBgBlur').value;
  const dim = Number(document.getElementById('setBgDim').value) / 100;
  document.getElementById('customBgLayer').style.filter = `blur(${blur}px)`;
  document.getElementById('customBgDim').style.opacity = String(dim);
}

async function applySelectedTheme(themeName) {
  const prevTheme = appState.data.theme || 'indigo';
  appState.data.theme = themeName;
  applyThemeUI(themeName);
  const sel = document.getElementById('setThemeSelect');
  if (sel) sel.value = themeName;
  const res = await fetch('/api/set-theme', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ theme: themeName })
  });
  const out = await res.json().catch(() => ({}));
  if ((prevTheme === 'transparent' || themeName === 'transparent') && prevTheme !== themeName && out.needsRelaunch) {
    showToast('Restarting window to apply transparency mode...');
    setTimeout(() => { fetch('/api/relaunch', { method: 'POST' }); }, 350);
  }
}

async function setTheme(themeName) {
  if (themeName === 'transparent' && appState.data.theme !== 'transparent') {
    const sel = document.getElementById('setThemeSelect');
    if (sel) sel.value = appState.data.theme || 'indigo';
    openConfirmModal(
      'Performance Warning',
      'Transparent Frosted Glass uses real-time desktop acrylic & translucent window compositing, which may reduce gaming FPS. ChronoPlay will restart briefly to enable window transparency.',
      'Switching back to Dark Mode or Dimmed White restores zero-overhead opaque rendering.',
      'Enable & Restart',
      async () => {
        await applySelectedTheme('transparent');
      },
      'warn'
    );
    return;
  }
  await applySelectedTheme(themeName);
}

async function updateSetting(key, val) {
  appState.data.settings = Object.assign(getSettings(), { [key]: val });
  applyThemeUI(appState.data.theme);
  renderFromCache();
  if (document.getElementById('settingsView').classList.contains('open')) renderSettingsUI();
  const res = await fetch('/api/save-settings', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ settings: { [key]: val } })
  });
  try {
    const out = await res.json();
    if (out.warning) showToast(out.warning);
  } catch (e) {}
}

function toggleBoolSetting(key) {
  const cur = getSettings()[key];
  updateSetting(key, !cur);
}

let lastStateSig = '';

function updatePerfWidgetUI() {
  const card = document.getElementById('perfCard');
  const s = getSettings();
  const p = appState.perf;
  const showWidget = Boolean(s.showPerfMonitor || s.enablePerfIntegration);
  if (!card || !showWidget || !p) {
    if (card) card.classList.remove('open');
    return;
  }
  card.classList.add('open');
  document.getElementById('perfCpu').textContent = `${Math.round(p.cpu || 0)}%`;
  document.getElementById('perfRam').textContent = `${Math.round(p.ramPct || 0)}%`;
  document.getElementById('perfRam').title = `${p.ramUsedGb} / ${p.ramTotalGb} GB`;
  const gpuEl = document.getElementById('perfGpu');
  gpuEl.textContent = p.gpuUtil !== null && p.gpuUtil !== undefined ? `${p.gpuUtil}%` : 'N/A';
  gpuEl.title = (p.vramUsedMb !== null && p.vramTotalMb) ? `VRAM: ${p.vramUsedMb} / ${p.vramTotalMb} MB` : 'GPU utilization';
  document.getElementById('perfGpuName').textContent = p.gpuName ? p.gpuName.replace('NVIDIA GeForce ', '') : '';
  const fpsCell = document.getElementById('perfFpsCell');
  const gridEl = document.getElementById('perfGrid');
  if (fpsCell && gridEl) {
    const showFps = Boolean(s.enablePerfIntegration && s.perfIncludeRtss);
    fpsCell.style.display = showFps ? 'block' : 'none';
    gridEl.classList.toggle('perf-4', showFps);
    const fpsEl = document.getElementById('perfFps');
    if (fpsEl) {
      if (p.rtssRunning && p.fps !== null && p.fps !== undefined) {
        fpsEl.textContent = `${p.fps}`;
        fpsEl.title = 'Live RivaTuner Statistics Server FPS';
      } else {
        fpsEl.textContent = p.rtssRunning ? '0' : 'N/A';
        fpsEl.title = p.rtssRunning ? 'Waiting for active 3D frame counter' : 'RTSS Not Running';
      }
    }
  }
}

function updateUndoUI() {
  const btn = document.getElementById('btnUndoSide');
  if (!btn) return;
  const avail = Boolean(appState.undoAvailable);
  btn.disabled = !avail;
  btn.style.opacity = avail ? '1' : '0.42';
  btn.title = avail ? `Undo: ${appState.undoLabel} (Ctrl+Z)` : 'Nothing to undo (Ctrl+Z)';
}

let defaultFilterApplied = false;
let _searchDebounceTimer = null;
let _lastRightPanelSig = '';

function scheduleSearchRender() {
  clearTimeout(_searchDebounceTimer);
  _searchDebounceTimer = setTimeout(() => { renderFromCache(true); }, 140);
}

function applyDefaultFilterToToolbar() {
  const df = getSettings().defaultFilter || 'all';
  const el = document.getElementById('statusFilter');
  if (el) el.value = df;
  renderFromCache(true);
}

let _refreshErrCount = 0;

async function apiPost(url, payload = {}) {
  try {
    const res = await fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload || {})
    });
    let out = null;
    try { out = await res.json(); } catch (e) { out = null; }
    if (!res.ok) {
      const msg = (out && (out.error || out.message)) || `Request failed (${res.status})`;
      showToast(msg);
      return out || { ok: false, error: msg };
    }
    return out || { ok: true };
  } catch (e) {
    showToast('Request failed — backend unavailable.');
    return { ok: false, error: 'Network error' };
  }
}

async function refresh(force = false) {
  if (!force && document.hidden) return;
  try {
    const revParam = (!force && appState && appState.rev) ? `?rev=${encodeURIComponent(appState.rev)}` : '';
    const res = await fetch('/api/state' + revParam);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const payload = await res.json();
    _refreshErrCount = 0;
    if (payload && payload.unchanged) {
      appState.live = payload.live || appState.live || {};
      appState.perf = payload.perf;
      appState.rev = payload.rev || appState.rev;
      const sU = getSettings();
      const liveU = appState.live || {};
      const gs = Boolean(sU.performanceMode !== false && liveU.activeGame && !liveU.isPaused);
      document.body.classList.toggle('perf-saver', gs);
      updatePerfWidgetUI();
      if (liveU.activeGame) {
        const tm = document.getElementById('liveTimer');
        if (tm) tm.textContent = fmtHMS(liveU.currentSessionSeconds);
        if (selectedGameId) updateDetailsLiveParts();
      }
      return;
    }
    appState = payload;
    const s = getSettings();
    const live = appState.live || {};
    const activeId = live.activeGame ? live.activeGame.id : '';
    const gamingSaver = Boolean(s.performanceMode !== false && live.activeGame && !live.isPaused);
    document.body.classList.toggle('perf-saver', gamingSaver);

    updatePerfWidgetUI();
    updateUndoUI();
    if (typeof updateNotifBadge === 'function') updateNotifBadge();
    if (typeof applyCompactModeUI === 'function') applyCompactModeUI(Boolean(s.compactMode));

    if (!defaultSortApplied && appState.data && appState.data.settings && appState.data.settings.defaultSort) {
      currentSort = appState.data.settings.defaultSort;
      defaultSortApplied = true;
    }
    if (!defaultFilterApplied && appState.data && appState.data.settings && appState.data.settings.defaultFilter) {
      const sf = document.getElementById('statusFilter');
      if (sf) sf.value = appState.data.settings.defaultFilter;
      defaultFilterApplied = true;
    }

    const sig = `${appState.rev || 0}|${activeId}|${live.isPaused ? 1 : 0}|${live.pauseOnBlur ? 1 : 0}`;
    if (!force && sig === lastStateSig) {
      if (live.activeGame) {
        const tm = document.getElementById('liveTimer');
        if (tm) tm.textContent = fmtHMS(live.currentSessionSeconds);
        if (selectedGameId) updateDetailsLiveParts();
      }
      return;
    }
    lastStateSig = sig;
    applyThemeUI(appState.data.theme);
    renderFromCache();
    if (selectedGameId) updateDetailsLiveParts();
    if (document.getElementById('scanBackdrop').style.display === 'grid') renderScanFolders();
    if (document.getElementById('settingsView').classList.contains('open')) renderSettingsUI();
    if (document.getElementById('timelineView').classList.contains('open')) renderTimelineView();
    if (document.getElementById('statsView').classList.contains('open')) renderStatisticsView();
    if (document.getElementById('homeView').classList.contains('open')) renderHomeView();
    if (document.getElementById('profileView').classList.contains('open') && !profileEditMode) renderProfileView();
  } catch (e) {
    _refreshErrCount += 1;
    if (_refreshErrCount === 3) showToast('Connection to ChronoPlay backend interrupted.');
  }
}

function toggleToolPopover(id, evt) {
  if (evt) evt.stopPropagation();
  const target = document.getElementById(id);
  const wasOpen = target.classList.contains('open');
  closePopovers();
  if (!wasOpen) {
    target.classList.add('open');
    if (id === 'filterPopover') document.getElementById('btnFilterPop').classList.add('is-open');
    if (id === 'sortPopover') document.getElementById('btnSortPop').classList.add('is-open');
  }
}
function closePopovers() {
  document.querySelectorAll('.tool-popover').forEach(p => p.classList.remove('open'));
  const fb = document.getElementById('btnFilterPop'); if (fb) fb.classList.remove('is-open');
  const sb = document.getElementById('btnSortPop'); if (sb) sb.classList.remove('is-open');
  if (typeof closeGameMenu === 'function') closeGameMenu();
}
document.addEventListener('click', closePopovers);

function setSort(mode) {
  currentSort = mode;
  closePopovers();
  renderFromCache();
}
function clearFilters() {
  document.getElementById('statusFilter').value = 'all';
  document.getElementById('genreFilter').value = 'all';
  document.getElementById('searchBox').value = '';
  closePopovers();
  renderFromCache();
}
function toggleViewMode() {
  const cur = getSettings().viewMode || 'grid';
  updateSetting('viewMode', cur === 'grid' ? 'list' : 'grid');
}

const LIB_INITIAL_BATCH = 96;
const LIB_APPEND_BATCH = 72;
let _libPendingItems = [];
let _libRenderedCount = 0;
let _libViewModeCache = 'grid';
let _libObserver = null;

function _buildGameCardHtml(g, s, viewMode) {
  const showPt = s.cardShowPlaytime !== false;
  const showGn = s.cardShowGenre !== false;
  const showSt = s.cardShowStatus !== false;
  const showFav = s.cardShowFav !== false;
  const showUpd = s.cardShowUpdates !== false;
  const coverSrc = g.logoUrl || g.iconUrl;
  const st = getCardStatus(g);
  const isSel = selectedIds.has(g.id);

  if (viewMode === 'list') {
    const thumb = coverSrc
      ? `<img class="list-thumb" loading="lazy" decoding="async" src="${esc(coverSrc)}" />`
      : `<div class="list-thumb">${esc(g.title.slice(0,2).toUpperCase())}</div>`;
    const listParts = [];
    if (showGn) listParts.push(esc(g.genre || g.exeName || 'PC Game'));
    if (showPt) listParts.push(fmtHours(g.liveTotal));
    listParts.push(fmtLastPlayed(g.lastPlayedIso, g.isRunning));
    return `
      <div class="game-list-row ${isSel ? 'selected' : ''}"
           onclick="handleCardClick(event, '${g.id}')"
           ondblclick="handleCardDblClick(event, '${g.id}')"
           oncontextmenu="openGameMenu(event, '${g.id}')"
           title="Click for Details &bull; Double-click to Play &bull; Right-click for options">
        ${thumb}
        <div class="list-info">
          <div class="list-title">${esc(g.title)}</div>
          <div class="list-sub">${listParts.join(' &bull; ')}</div>
        </div>
        ${showSt ? `<span class="status-badge ${st.cls}"><span class="s-dot"></span>${st.label}</span>` : ''}
        ${renderCardActionBtn(g, true)}
      </div>`;
  }

  const coverHtml = coverSrc
    ? `<img class="game-cover-img" loading="lazy" decoding="async" src="${esc(coverSrc)}" />`
    : `<div class="game-cover-fallback">${esc(g.title.slice(0,2).toUpperCase())}</div>`;
  const isFav = (g.collections || []).includes('Favorites');
  const favSvg = isFav
    ? `<svg width="12" height="12" viewBox="0 0 24 24" fill="currentColor" stroke="currentColor" stroke-width="2"><path d="M19 21l-7-5-7 5V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z"/></svg>`
    : `<svg width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M19 21l-7-5-7 5V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z"/></svg>`;
  const forceClass = (g.isRunning || g.exeMissing) ? 'force-actions' : '';
  const subParts = [];
  if (showPt) subParts.push(g.liveTotal > 0 ? fmtHumanDur(g.liveTotal) : 'Unplayed');
  if (showGn && g.genre) subParts.push(g.genre.split(',')[0].trim());
  const subLine = subParts.join(' \u2022 ');

  return `
    <div class="game-card ${forceClass} ${isSel ? 'selected' : ''}"
         onclick="handleCardClick(event, '${g.id}')"
         ondblclick="handleCardDblClick(event, '${g.id}')"
         oncontextmenu="openGameMenu(event, '${g.id}')"
         title="Click for Details &bull; Double-click to Play &bull; Right-click for menu">
      ${coverHtml}
      <div class="game-cover-shade"></div>
      <div class="select-check">&#10003;</div>
      <div class="card-top-row">
        ${showSt ? `<span class="status-badge ${st.cls}"><span class="s-dot"></span>${st.label}</span>` : '<span></span>'}
        ${(showUpd && g.updateInfo && g.updateInfo.updateAvailable && !g.excludeUpdates) ? '<span class="upd-badge" title="Update / Recent Patch Detected">Update</span>' : ''}
        ${showFav ? `<button class="fav-btn ${isFav ? 'active' : ''}" title="${isFav ? 'In Favorites (click to remove)' : 'Bookmark to Favorites'}" onclick="toggleFavorite('${g.id}', event)">${favSvg}<span class="fav-label">${isFav ? 'Saved' : 'Bookmark'}</span></button>` : ''}
      </div>
      <div class="card-bottom">
        <div class="card-title-block">
          <div class="game-title" title="${esc(g.title)}">${esc(g.title)}</div>
          ${subLine ? `<div class="card-meta">${esc(subLine)}</div>` : ''}
        </div>
        <div class="card-hover-play">${renderCardActionBtn(g, false)}</div>
      </div>
    </div>`;
}

function appendNextLibraryBatch() {
  const listEl = document.getElementById('gameList');
  if (!listEl || _libRenderedCount >= _libPendingItems.length) return;
  const s = getSettings();
  const nextEnd = Math.min(_libPendingItems.length, _libRenderedCount + LIB_APPEND_BATCH);
  const chunkHtml = _libPendingItems.slice(_libRenderedCount, nextEnd).map(g => _buildGameCardHtml(g, s, _libViewModeCache)).join('');
  _libRenderedCount = nextEnd;
  const sent = document.getElementById('libLoadMoreSentinel');
  if (sent) sent.insertAdjacentHTML('beforebegin', chunkHtml);
  else listEl.insertAdjacentHTML('beforeend', chunkHtml);
  if (sent) {
    const rem = _libPendingItems.length - _libRenderedCount;
    if (rem <= 0) {
      if (_libObserver) _libObserver.disconnect();
      sent.remove();
    } else {
      sent.textContent = `Load more (${rem} remaining)`;
    }
  }
}

function renderFromCache(libOnly = false) {
  const { data, live } = appState;
  const s = getSettings();
  const sessions = data.sessions || [];
  const allGames = getEnrichedLibraryGames();

  if (!libOnly) {
    // Populate dynamic genre filter dropdown
    const genreSel = document.getElementById('genreFilter');
    const prevGenre = genreSel.value || 'all';
    const genresSet = new Set();
    allGames.forEach(g => {
      (g.genre || '').split(',').map(x => x.trim()).filter(Boolean).forEach(x => genresSet.add(x));
    });
    const sortedGenres = [...genresSet].sort((a, b) => a.localeCompare(b));
    genreSel.innerHTML = `<option value="all">All Genres</option>` + sortedGenres.map(gn => `<option value="${esc(gn)}">${esc(gn)}</option>`).join('');
    if (sortedGenres.includes(prevGenre)) genreSel.value = prevGenre;

    // Sidebar Collections
    const cols = data.collections || [];
    const installedCount = allGames.filter(g => g.launchPath && !g.exeMissing).length;
    const libVisible = !document.getElementById('homeView').classList.contains('open')
      && !document.getElementById('timelineView').classList.contains('open')
      && !document.getElementById('settingsView').classList.contains('open')
      && !document.getElementById('statsView').classList.contains('open')
      && !document.getElementById('storageView').classList.contains('open')
      && !document.getElementById('profileView').classList.contains('open');
    const libActive = libVisible;
    syncPrimaryNavButtons();
    const navHtml = [
      `<button class="nav-btn ${(libActive && selectedCollection === 'ALL') ? 'active' : ''}" onclick="selectCollection('ALL')"><span class="nav-left-inner">All Games</span><span class="badge-count">${allGames.length}</span></button>`,
      `<button class="nav-btn ${(libActive && selectedCollection === 'INSTALLED') ? 'active' : ''}" onclick="selectCollection('INSTALLED')"><span class="nav-left-inner">Installed</span><span class="badge-count">${installedCount}</span></button>`,
      ...cols.map(c => {
        const cnt = allGames.filter(g => (g.collections || []).includes(c)).length;
        const enc = encodeURIComponent(c);
        return `<button class="nav-btn ${(libActive && selectedCollection === c) ? 'active' : ''}" onclick="selectCollection(decodeURIComponent('${enc}'))"><span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">${esc(c)}</span><span class="nav-right"><span class="nav-del" title="Remove category" onclick="deleteCollection(decodeURIComponent('${enc}'), event)">&#10005;</span><span class="badge-count">${cnt}</span></span></button>`;
      })
    ].join('');
    document.getElementById('collectionNav').innerHTML = navHtml;
    const smartCols = data.smartCollections || [];
    const activeSmart = smartCols.find(sc => `SMART:${sc.id}` === selectedCollection);
    if (typeof renderSmartCollectionsNav === 'function') renderSmartCollectionsNav(allGames, libActive);
    document.getElementById('libHeaderTitle').textContent =
      selectedCollection === 'ALL' ? 'All Games' :
      (selectedCollection === 'INSTALLED' ? 'Installed Games' :
      (selectedCollection === 'RECENT' ? 'Recently Played' :
      (selectedCollection === 'BACKLOG' ? 'Play Next Queue' :
      (activeSmart ? `${activeSmart.icon || '⚡'} ${activeSmart.name}` : selectedCollection))));

    // Sidebar Quick Launch (Dedicated pinned list with reorder, unpin, hover Play & Alt+1..9)
    const qlOrder = data.quickLaunch || [];
    const allById = {};
    allGames.forEach(x => { allById[x.id] = x; });
    const qlGames = qlOrder.map(id => allById[id]).filter(Boolean);
    document.getElementById('quickLaunchNav').innerHTML = qlGames.length ? qlGames.map((fg, idx) => {
      const thumbImg = fg.iconUrl || fg.logoUrl;
      const iconHtml = thumbImg
        ? `<img loading="lazy" decoding="async" src="${esc(thumbImg)}" style="width:18px;height:18px;border-radius:5px;object-fit:cover;flex-shrink:0;" />`
        : `<span style="width:18px;height:18px;border-radius:5px;background:var(--pill-bg);display:grid;place-items:center;font-size:9px;font-weight:700;color:var(--accent);flex-shrink:0;">${esc(fg.title.slice(0,2).toUpperCase())}</span>`;
      const kbd = (s.quickShortcuts && idx < 9) ? `<span class="ql-kbd badge-count" style="font-size:11px;">Alt+${idx+1}</span>` : '';
      return `
        <div class="ql-item" draggable="true" data-ql-id="${fg.id}"
             ondragstart="qlDragStart(event, '${fg.id}')"
             ondragover="qlDragOver(event)"
             ondrop="qlDrop(event, '${fg.id}')"
             ondragend="qlDragEnd(event)"
             onclick="openGameDetails('${fg.id}')"
             title="Click for Details &bull; Hover to Play or Reorder">
          <span style="display:flex;align-items:center;gap:7px;min-width:0;flex:1;">
            ${iconHtml}
            <span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:12px;font-weight:500;">${esc(fg.title)}</span>
          </span>
          ${kbd}
          <span class="ql-actions" onclick="event.stopPropagation()">
            ${fg.launchPath && !fg.exeMissing ? `<button class="ql-btn" title="Play" onclick="launchGame('${fg.id}')">&#9654;</button>` : ''}
            ${idx > 0 ? `<button class="ql-btn" title="Move Up" onclick="reorderQuickLaunch('${fg.id}', -1)">&#8593;</button>` : ''}
            ${idx < qlGames.length - 1 ? `<button class="ql-btn" title="Move Down" onclick="reorderQuickLaunch('${fg.id}', 1)">&#8595;</button>` : ''}
            <button class="ql-btn del" title="Remove from Quick Launch" onclick="pinQuickLaunch('${fg.id}', 'remove')">&#10005;</button>
          </span>
        </div>`;
    }).join('') : '<span style="font-size:11px;color:var(--dim);padding:2px 8px;">Right-click a game &rarr; Add to Quick Launch</span>';
  }

  // Filter & Sort Library (skip heavy DOM work if Library is hidden)
  const libOpenNow = document.getElementById('libraryView').style.display !== 'none';
  if (libOpenNow) {
    const stFilter = document.getElementById('statusFilter').value;
    const gnFilter = document.getElementById('genreFilter').value;
    const hasFilter = stFilter !== 'all' || gnFilter !== 'all';
    const filterBtn = document.getElementById('btnFilterPop');
    filterBtn.classList.toggle('has-filter', hasFilter);
    filterBtn.setAttribute('data-tip', hasFilter ? 'Filter games (active)' : 'Filter games');

    const sortLabels = { recent: 'Recently Played', alpha: 'Name (A-Z)', genre: 'Genre', playtime: 'Most Played', sessions: 'Most Sessions' };
    const defSort = s.defaultSort || 'recent';
    const hasCustomSort = currentSort !== defSort;
    const sortBtn = document.getElementById('btnSortPop');
    sortBtn.classList.toggle('has-sort', hasCustomSort);
    sortBtn.setAttribute('data-tip', `Sort: ${sortLabels[currentSort] || currentSort}`);

    document.getElementById('btnSelectMode').classList.toggle('active', selectModeActive);
    document.querySelectorAll('#sortPopover .pop-option').forEach(b => b.classList.toggle('active', b.dataset.sort === currentSort));

    const missingGames = allGames.filter(g => g.exeMissing);
    const brokenBadge = document.getElementById('brokenWarnBadge');
    if (brokenBadge) {
      if (missingGames.length > 0) {
        brokenBadge.style.display = 'inline-flex';
        brokenBadge.textContent = `! ${missingGames.length} Broken Shortcut${missingGames.length === 1 ? '' : 's'}`;
      } else {
        brokenBadge.style.display = 'none';
      }
    }

    const viewMode = s.viewMode || 'grid';
    const viewBtn = document.getElementById('btnViewToggle');
    if (viewBtn) {
      viewBtn.classList.toggle('active', viewMode === 'list');
      viewBtn.setAttribute('data-tip', viewMode === 'grid' ? 'Switch to List view' : 'Switch to Grid view');
    }
    document.getElementById('viewToggleIcon').innerHTML = viewMode === 'grid'
      ? '<line x1="8" y1="6" x2="21" y2="6"/><line x1="8" y1="12" x2="21" y2="12"/><line x1="8" y1="18" x2="21" y2="18"/><circle cx="4" cy="6" r="1"/><circle cx="4" cy="12" r="1"/><circle cx="4" cy="18" r="1"/>'
      : '<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>';

    const q = document.getElementById('searchBox').value.trim().toLowerCase();
    const activeSmartCol = (data.smartCollections || []).find(sc => `SMART:${sc.id}` === selectedCollection);
    const pnSet = new Set(data.playNext || []);
    let filtered = allGames.filter(g => {
      if (selectedCollection === 'INSTALLED' && (!g.launchPath || g.exeMissing)) return false;
      else if (selectedCollection === 'RECENT' && g.lastPlayedTs <= 0) return false;
      else if (selectedCollection === 'BACKLOG' && !pnSet.has(g.id) && String(g.status || '').toLowerCase() !== 'backlog') return false;
      else if (activeSmartCol) { if (!evalSmartCollection(g, activeSmartCol, data)) return false; }
      else if (selectedCollection !== 'ALL' && selectedCollection !== 'INSTALLED' && selectedCollection !== 'RECENT' && selectedCollection !== 'BACKLOG' && !(g.collections || []).includes(selectedCollection)) return false;
      if (q) {
        const hay = `${g.title} ${g.exeName || ''} ${g.genre || ''} ${(g.tags || []).join(' ')} ${(g.collections || []).join(' ')} ${g.status || ''}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      if (stFilter === 'installed' && (!g.launchPath || g.exeMissing)) return false;
      if (stFilter === 'running' && !g.isRunning) return false;
      if (stFilter === 'favorites' && !(g.collections || []).includes('Favorites')) return false;
      if (stFilter === 'missing' && !g.exeMissing) return false;
      if (stFilter === 'unplayed' && g.liveTotal > 0) return false;
      if (stFilter === 'updates' && !(g.updateInfo && g.updateInfo.updateAvailable && !g.excludeUpdates)) return false;
      if (gnFilter !== 'all') {
        const gs = (g.genre || '').split(',').map(x => x.trim().toLowerCase());
        if (!gs.includes(gnFilter.toLowerCase())) return false;
      }
      return true;
    });

    if (currentSort === 'alpha') {
      filtered.sort((a, b) => a.title.localeCompare(b.title));
    } else if (currentSort === 'genre') {
      filtered.sort((a, b) => ((a.genre || 'zzzz').toLowerCase()).localeCompare((b.genre || 'zzzz').toLowerCase()) || a.title.localeCompare(b.title));
    } else if (currentSort === 'recent') {
      filtered.sort((a, b) => (b.lastPlayedTs - a.lastPlayedTs) || (b.liveTotal - a.liveTotal) || a.title.localeCompare(b.title));
    } else if (currentSort === 'sessions') {
      filtered.sort((a, b) => (b.sessCount - a.sessCount) || (b.liveTotal - a.liveTotal));
    } else {
      filtered.sort((a, b) => (b.liveTotal - a.liveTotal) || a.title.localeCompare(b.title));
    }

    const chips = [];
    if (stFilter !== 'all') chips.push(`<span class="filter-chip" onclick="document.getElementById('statusFilter').value='all';renderFromCache(true);">Status: ${esc(stFilter)} &#10005;</span>`);
    if (gnFilter !== 'all') chips.push(`<span class="filter-chip" onclick="document.getElementById('genreFilter').value='all';renderFromCache(true);">Genre: ${esc(gnFilter)} &#10005;</span>`);
    document.getElementById('activeFilterChips').innerHTML = chips.join('');
    document.getElementById('filteredCount').textContent = `${filtered.length} game${filtered.length === 1 ? '' : 's'}`;

    const emptyEl = document.getElementById('emptyWelcome');
    const scrollEl = emptyEl ? emptyEl.parentElement : null;
    const listEl = document.getElementById('gameList');
    lastFilteredIds = filtered.map(g => g.id);

    if (_libObserver) { _libObserver.disconnect(); _libObserver = null; }
    if (allGames.length === 0) {
      emptyEl.classList.add('show');
      if (scrollEl) scrollEl.classList.add('is-empty');
      listEl.className = 'game-grid';
      listEl.innerHTML = '';
    } else {
      emptyEl.classList.remove('show');
      if (scrollEl) scrollEl.classList.remove('is-empty');
      _libViewModeCache = viewMode;
      _libPendingItems = filtered;
      if (viewMode === 'list') {
        listEl.className = 'game-list-view';
      } else {
        let sizeCls = '';
        if ((s.cardSize || 'auto') === 'auto') {
          if (filtered.length === 1) sizeCls = ' size-1';
          else if (filtered.length <= 3) sizeCls = ' size-few';
          else if (filtered.length <= 10) sizeCls = ' size-med';
          else sizeCls = ' size-dense';
        }
        listEl.className = 'game-grid' + sizeCls;
      }
      if (!filtered.length) {
        listEl.innerHTML = `<p style="color:var(--dim); font-size:13px; ${viewMode === 'grid' ? 'grid-column:1/-1;' : ''}">No games match your current filter.</p>`;
      } else {
        const initCount = filtered.length <= 120 ? filtered.length : LIB_INITIAL_BATCH;
        _libRenderedCount = initCount;
        let html = filtered.slice(0, initCount).map(g => _buildGameCardHtml(g, s, viewMode)).join('');
        if (initCount < filtered.length) {
          html += `<button id="libLoadMoreSentinel" class="btn ghost-sm" style="grid-column:1/-1; justify-self:center; margin-top:6px;" onclick="appendNextLibraryBatch()">Load more (${filtered.length - initCount} remaining)</button>`;
        }
        listEl.innerHTML = html;
        const sent = document.getElementById('libLoadMoreSentinel');
        if (sent && window.IntersectionObserver) {
          _libObserver = new IntersectionObserver((entries) => {
            if (entries.some(e => e.isIntersecting)) appendNextLibraryBatch();
          }, { root: scrollEl || null, rootMargin: '220px' });
          _libObserver.observe(sent);
        }
      }
    }
    renderLibraryShelves(allGames, s);
    updateBulkBar();
  }

  if (libOnly) return;

  // Skip Right Panel DOM work unless state, game list, or minute changed
  const actMin = live.activeGame ? Math.floor((live.currentSessionSeconds || 0) / 60) : -1;
  const rpSig = `${appState.rev || 0}|${sessions.length}|${live.activeGame ? live.activeGame.id : ''}|${live.isPaused ? 1 : 0}|${actMin}`;
  if (rpSig === _lastRightPanelSig) return;
  _lastRightPanelSig = rpSig;

  const gameMap = {};
  let grandTotal = 0;
  allGames.forEach(g => { grandTotal += g.liveTotal; gameMap[g.id] = g; });

  // RIGHT PANEL: 1) Currently Playing
  const nowCard = document.getElementById('nowCard');
  const pill = document.getElementById('statusPill');
  const sText = document.getElementById('statusText');
  const aTitle = document.getElementById('activeTitle');
  const aSub = document.getElementById('activeSub');
  const timer = document.getElementById('liveTimer');
  const heroBg = document.getElementById('heroBg');
  const coverWrap = document.getElementById('heroCoverWrap');
  const quickPlay = document.getElementById('heroQuickPlay');

  if (live.activeGame) {
    nowCard.className = 'now-card ' + (live.isPaused ? 'is-paused' : 'is-live');
    pill.className = 'status-pill ' + (live.isPaused ? 'paused' : 'active');
    sText.textContent = live.isPaused ? 'AUTO-PAUSED (ALT-TABBED)' : 'CURRENTLY PLAYING';
    aTitle.textContent = live.activeGame.title;
    aSub.textContent = `Active process: ${live.activeExe}`;
    timer.textContent = fmtHMS(live.currentSessionSeconds);
    quickPlay.innerHTML = `<button class="btn ghost-sm" onclick="openGameDetails('${live.activeGame.id}')">Details</button>`;
    const heroImg = live.activeGame.logoUrl || live.activeGame.iconUrl;
    heroBg.style.backgroundImage = heroImg ? `url('${heroImg}')` : 'none';
    coverWrap.innerHTML = heroImg
      ? `<img class="now-cover" src="${esc(heroImg)}" />`
      : `<div class="now-cover">${esc(live.activeGame.title.slice(0,2).toUpperCase())}</div>`;
  } else {
    nowCard.className = 'now-card';
    const sortedByRecent = [...allGames].sort((a, b) => (b.lastPlayedTs - a.lastPlayedTs) || (b.liveTotal - a.liveTotal));
    const topGame = sortedByRecent.find(g => g.launchPath && !g.exeMissing);
    pill.className = 'status-pill';
    sText.textContent = 'LAUNCHER READY';
    aTitle.textContent = topGame ? topGame.title : 'No Game Running';
    aSub.textContent = topGame ? 'Last played — ready to launch' : 'Add or scan PC games';
    timer.textContent = '00:00:00';
    if (topGame) {
      const heroImg = topGame.logoUrl || topGame.iconUrl;
      heroBg.style.backgroundImage = heroImg ? `url('${heroImg}')` : 'none';
      coverWrap.innerHTML = heroImg
        ? `<img class="now-cover" src="${esc(heroImg)}" />`
        : `<div class="now-cover">${esc(topGame.title.slice(0,2).toUpperCase())}</div>`;
      quickPlay.innerHTML = `<button class="btn play" onclick="launchGame('${topGame.id}')">&#9654; Play</button>`;
    } else {
      heroBg.style.backgroundImage = 'none';
      coverWrap.innerHTML = `<div class="now-cover">CP</div>`;
      quickPlay.innerHTML = '';
    }
  }

  // RIGHT PANEL: 2) Statistics, 3) Most Played, 4) Weekly Activity, 5) Recent Activity
  const days = [];
  for (let i = 6; i >= 0; i--) {
    const d = new Date();
    d.setDate(d.getDate() - i);
    days.push({ key: d.toDateString(), label: d.toLocaleDateString(undefined, { weekday: 'short' }), sec: 0 });
  }
  const todayGamesSet = new Set();
  const todayKey = new Date().toDateString();
  sessions.forEach(sess => {
    const k = new Date(sess.startTime).toDateString();
    const found = days.find(d => d.key === k);
    if (found) found.sec += (sess.durationSeconds || 0);
    if (k === todayKey && sess.gameId) todayGamesSet.add(sess.gameId);
  });
  if (live.activeGame) {
    days[6].sec += live.currentSessionSeconds;
    todayGamesSet.add(live.activeGame.id);
  }

  const maxDay = Math.max(...days.map(d => d.sec), 60);
  document.getElementById('weekChart').innerHTML = days.map(d => {
    const h = Math.max(6, Math.round((d.sec / maxDay) * 52));
    return `<div class="chart-col" title="${fmtHMS(d.sec)}"><div class="chart-bar" style="height:${h}px"></div><div class="chart-day">${d.label}</div></div>`;
  }).join('');

  const topByTime = [...allGames].sort((a, b) => b.liveTotal - a.liveTotal);
  const todayMins = Math.floor(days[6].sec / 60);
  const todayStr = todayMins >= 60 ? (todayMins / 60).toFixed(1) + 'h' : todayMins + 'm';
  document.getElementById('kpiTotal').textContent = fmtHours(grandTotal);
  document.getElementById('kpiGames').textContent = allGames.length;
  document.getElementById('kpiToday').textContent = `${todayGamesSet.size} (${todayStr})`;

  const mpCard = document.getElementById('mostPlayedCard');
  if (topByTime.length && topByTime[0].liveTotal > 0) {
    const top = topByTime[0];
    currentMostPlayedId = top.id;
    const mpImg = top.logoUrl || top.iconUrl;
    const prevCover = mpCard.querySelector('.mp-cover');
    if (prevCover) {
      prevCover.outerHTML = mpImg
        ? `<img class="mp-cover" loading="lazy" decoding="async" src="${esc(mpImg)}" />`
        : `<div class="mp-cover">${esc(top.title.slice(0,2).toUpperCase())}</div>`;
    }
    document.getElementById('kpiTop').textContent = top.title;
    document.getElementById('kpiTopSub').textContent = `${fmtHumanDur(top.liveTotal)} • ${top.sessCount} session${top.sessCount===1?'':'s'}`;
  } else {
    currentMostPlayedId = topByTime.length ? topByTime[0].id : null;
    document.getElementById('kpiTop').textContent = topByTime.length ? topByTime[0].title : '—';
    document.getElementById('kpiTopSub').textContent = 'No playtime recorded yet';
  }

  document.getElementById('sessionCount').textContent = `${sessions.length} logs`;
  document.getElementById('sessionList').innerHTML = sessions.length ? sessions.slice(0, 20).map(sess => {
    const g = gameMap[sess.gameId] || { title: 'Unknown Game' };
    const dateStr = new Date(sess.startTime).toLocaleDateString(undefined, { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' });
    return `
      <div class="session-row" onclick="${gameMap[sess.gameId] ? `openGameDetails('${sess.gameId}')` : ''}">
        <div style="min-width:0;">
          <div style="font-weight:600; color:var(--text-strong); white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${esc(g.title)}</div>
          <div style="font-size:11.5px; color:var(--dim);">${dateStr}</div>
        </div>
        <div class="session-badge">+${fmtHMS(sess.durationSeconds)}</div>
      </div>`;
  }).join('') : '<p style="color:var(--dim); font-size:12px;">Completed sessions will appear here automatically.</p>';
  if (document.getElementById('homeView').classList.contains('open')) renderHomeView();
}

function getCardStatus(g) {
  if (g.isRunning) return g.isPaused ? { cls: 'paused', label: 'Paused' } : { cls: 'running', label: 'Running' };
  if (g.exeMissing) return { cls: 'missing', label: 'Missing' };
  if (g.liveTotal <= 0) return { cls: 'unplayed', label: 'Unplayed' };
  return { cls: 'ready', label: 'Ready' };
}

function renderCardActionBtn(g, stopProp) {
  const sp = stopProp ? 'event.stopPropagation();' : 'event.stopPropagation();';
  if (g.isRunning) return `<button class="btn play running" onclick="${sp}">Running</button>`;
  if (g.exeMissing) return `<button class="btn warn-btn" onclick="${sp}locateGame('${g.id}')">Locate .EXE</button>`;
  if (g.launchPath) return `<button class="btn play" onclick="${sp}launchGame('${g.id}')">&#9654; Play</button>`;
  return `<button class="btn ghost-sm" onclick="${sp}locateGame('${g.id}')">Set .EXE</button>`;
}

function renderLibraryShelves(allGames, settings) {
  const container = document.getElementById('libraryShelves');
  if (!settings.showShelves || allGames.length === 0) {
    container.innerHTML = '';
    return;
  }
  const sections = [];
  const recent = [...allGames].filter(g => g.lastPlayedTs > 0).sort((a, b) => b.lastPlayedTs - a.lastPlayedTs).slice(0, 4);
  if (recent.length) {
    sections.push(`
      <div class="shelf-section">
        <div class="shelf-head"><h3>Jump Back In</h3><span class="shelf-sub">Recently played</span></div>
        <div class="shelf-row">${recent.map(renderShelfMiniCard).join('')}</div>
      </div>`);
  }
  const rediscover = [...allGames].filter(g => g.liveTotal === 0 || (g.lastPlayedTs > 0 && Date.now() - g.lastPlayedTs > 7 * 86400000)).slice(0, 4);
  if (rediscover.length) {
    sections.push(`
      <div class="shelf-section">
        <div class="shelf-head"><h3>Rediscover</h3><span class="shelf-sub">Unplayed or haven't played lately</span></div>
        <div class="shelf-row">${rediscover.map(renderShelfMiniCard).join('')}</div>
      </div>`);
  }
  container.innerHTML = sections.join('');
}

function renderShelfMiniCard(g) {
  const img = g.logoUrl || g.iconUrl;
  const thumb = img ? `<img class="shelf-mini-img" src="${esc(img)}" />` : `<div class="shelf-mini-img">${esc(g.title.slice(0,2).toUpperCase())}</div>`;
  return `
    <div class="shelf-mini-card" onclick="openGameDetails('${g.id}')">
      ${thumb}
      <div style="min-width:0; flex:1;">
        <div style="font-size:12.5px; font-weight:600; color:var(--text-strong); white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${esc(g.title)}</div>
        <div style="font-size:11px; color:var(--dim);">${g.liveTotal > 0 ? fmtHumanDur(g.liveTotal) : 'Unplayed'}</div>
      </div>
    </div>`;
}

function openMostPlayedDetails() {
  if (currentMostPlayedId) openGameDetails(currentMostPlayedId);
}

/* ==========================================
 * DEDICATED GAME DETAILS PAGE
 * ========================================== */
let lastMainView = 'home';

function syncPrimaryNavButtons() {
  const homeOpen = document.getElementById('homeView').classList.contains('open');
  const statsOpen = document.getElementById('statsView').classList.contains('open');
  const tlOpen = document.getElementById('timelineView').classList.contains('open');
  const stOpen = document.getElementById('storageView').classList.contains('open');
  const prOpen = document.getElementById('profileView').classList.contains('open');
  const setOpen = document.getElementById('settingsView').classList.contains('open');
  const detOpen = document.getElementById('gameDetailsView').classList.contains('open');
  const libOpen = !homeOpen && !statsOpen && !tlOpen && !stOpen && !prOpen && !setOpen && !detOpen;
  const bh = document.getElementById('btnNavHome'); if (bh) bh.classList.toggle('active', homeOpen);
  const bl = document.getElementById('btnNavLibrary'); if (bl) bl.classList.toggle('active', libOpen);
  const bs = document.getElementById('btnNavStats'); if (bs) bs.classList.toggle('active', statsOpen);
  const bt = document.getElementById('btnNavTimeline'); if (bt) bt.classList.toggle('active', tlOpen);
  const bst = document.getElementById('btnNavStorage'); if (bst) bst.classList.toggle('active', stOpen);
  const bp = document.getElementById('btnNavProfile'); if (bp) bp.classList.toggle('active', prOpen);
}

function hideAllMainViews() {
  closePopovers();
  if (_libObserver) { _libObserver.disconnect(); _libObserver = null; }
  ['gameDetailsView', 'settingsView', 'timelineView', 'statsView', 'storageView', 'profileView', 'homeView'].forEach(id => {
    const el = document.getElementById(id);
    if (el) el.classList.remove('open');
  });
  const lv = document.getElementById('libraryView');
  if (lv) lv.style.display = 'none';
}

function openHome() {
  lastMainView = 'home';
  selectedGameId = null;
  hideAllMainViews();
  document.getElementById('homeView').classList.add('open');
  renderFromCache();
  renderHomeView();
}

function openLibrary() {
  lastMainView = 'library';
  selectedGameId = null;
  hideAllMainViews();
  document.getElementById('libraryView').style.display = 'flex';
  renderFromCache();
}

function openGameDetails(gameId, scrollTarget = null) {
  if (document.getElementById('homeView').classList.contains('open')) lastMainView = 'home';
  else if (document.getElementById('statsView').classList.contains('open')) lastMainView = 'stats';
  else if (document.getElementById('timelineView').classList.contains('open')) lastMainView = 'timeline';
  else if (document.getElementById('storageView').classList.contains('open')) lastMainView = 'storage';
  else if (document.getElementById('profileView').classList.contains('open')) lastMainView = 'profile';
  else if (document.getElementById('libraryView').style.display !== 'none') lastMainView = 'library';

  selectedGameId = gameId;
  activeNoteTab = 'general';
  hideAllMainViews();
  const dv = document.getElementById('gameDetailsView');
  dv.classList.add('open');
  syncPrimaryNavButtons();
  renderDetailsView();
  if (scrollTarget) {
    setTimeout(() => {
      const el = document.getElementById(scrollTarget);
      if (el) el.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }, 50);
  }
}

function closeGameDetails() {
  selectedGameId = null;
  document.getElementById('gameDetailsView').classList.remove('open');
  if (lastMainView === 'home') openHome();
  else if (lastMainView === 'stats') openStatistics(statsActiveTab);
  else if (lastMainView === 'timeline') openTimeline(timelineRange);
  else if (lastMainView === 'storage') openStorage();
  else if (lastMainView === 'profile') openProfile();
  else openLibrary();
}

function getEnrichedGame(gameId) {
  const { data, live } = appState;
  const g = (data.games || []).find(x => x.id === gameId);
  if (!g) return null;
  const sessions = (data.sessions || []).filter(s => s.gameId === gameId);
  const isRunning = live.activeGame && live.activeGame.id === g.id;
  const extra = isRunning ? live.currentSessionSeconds : 0;
  const latestSess = sessions.length ? Math.max(...sessions.map(s => new Date(s.endTime || s.startTime).getTime() || 0)) : 0;
  const storedTs = g.lastPlayed ? (new Date(g.lastPlayed).getTime() || 0) : 0;
  const lastTs = isRunning ? Date.now() : Math.max(latestSess, storedTs);
  return {
    ...g,
    isRunning,
    isPaused: isRunning && live.isPaused,
    liveTotal: (g.totalSeconds || 0) + extra,
    gameSessions: sessions,
    lastPlayedTs: lastTs,
    lastPlayedIso: lastTs ? new Date(lastTs).toISOString() : '',
  };
}

function renderDetailsView() {
  const g = getEnrichedGame(selectedGameId);
  if (!g) { closeGameDetails(); return; }
  const dv = document.getElementById('gameDetailsView');
  const heroImg = g.bannerUrl || g.logoUrl || g.iconUrl;
  const st = getCardStatus(g);
  const isFav = (g.collections || []).includes('Favorites');
  const achs = g.achievements || [];
  const unlockedCount = achs.filter(a => a.unlocked).length;
  const avgSec = g.gameSessions.length ? Math.round(g.gameSessions.reduce((a, s) => a + (s.durationSeconds || 0), 0) / g.gameSessions.length) : 0;
  const favIdx = (appState.data.games || []).filter(x => (x.collections || []).includes('Favorites') && x.launchPath && !x.exeMissing).findIndex(x => x.id === g.id);
  const shortcutLabel = favIdx >= 0 && favIdx < 9 ? `Alt+${favIdx + 1}` : 'Pin to Favorites';

  let playBtn;
  if (g.isRunning) playBtn = `<button class="btn play play-lg running">Running (${fmtHMS(appState.live.currentSessionSeconds)})</button>`;
  else if (g.exeMissing) playBtn = `<button class="btn warn-btn play-lg" onclick="locateGame('${g.id}')">&#9888; Locate Missing .EXE</button>`;
  else if (g.launchPath) playBtn = `<button class="btn play play-lg" onclick="launchGame('${g.id}')">&#9654; Play</button>`;
  else playBtn = `<button class="btn primary play-lg" onclick="locateGame('${g.id}')">Set Executable</button>`;

  const tags = [];
  if (g.status && g.status !== 'Unset') tags.push(`<span class="tag-pill" style="background:var(--accent-soft);color:var(--accent);border-color:var(--accent-border);">${esc(g.status)}</span>`);
  if (g.genre) g.genre.split(',').forEach(x => { if (x.trim()) tags.push(`<span class="tag-pill">${esc(x.trim())}</span>`); });
  (g.tags || []).forEach(t => { if (t.trim()) tags.push(`<span class="tag-pill">#${esc(t.trim())}</span>`); });
  (g.collections || []).forEach(c => tags.push(`<span class="tag-pill">${esc(c)}</span>`));

  const upd = (g.updateInfo && typeof g.updateInfo === 'object') ? g.updateInfo : {};
  const perfStats = (g.perfStats && typeof g.perfStats === 'object') ? g.perfStats : {};
  const showPerfDet = Boolean(getSettings().enablePerfIntegration);
  const backLabel = lastMainView === 'home' ? 'Home' : (lastMainView === 'stats' ? 'Statistics' : (lastMainView === 'timeline' ? 'Timeline' : (lastMainView === 'storage' ? 'Storage' : (lastMainView === 'profile' ? 'Profile' : 'Library'))));

  const meta = (g.metadata && typeof g.metadata === 'object') ? g.metadata : {};
  const metaRows = [];
  if (meta.developers && meta.developers.length) metaRows.push(['Developer', meta.developers.join(', ')]);
  if (meta.publishers && meta.publishers.length) metaRows.push(['Publisher', meta.publishers.join(', ')]);
  if (meta.releaseDate) metaRows.push(['Release Date', meta.releaseDate]);
  if (meta.category) metaRows.push(['Category', meta.category]);
  if (meta.franchise) metaRows.push(['Series / Franchise', meta.franchise]);
  if (typeof meta.rating === 'number') metaRows.push(['IGDB Rating', `${meta.rating} / 100`]);
  if (meta.platforms && meta.platforms.length) metaRows.push(['Platforms', meta.platforms.join(', ')]);
  if (meta.source) metaRows.push(['Source', `${meta.source}${meta.retrievedAt ? ' (' + meta.retrievedAt + ')' : ''}`]);
  const hasMetaBlock = Boolean(meta.summary || metaRows.length || (meta.websites && meta.websites.length));
  const shots = Array.isArray(meta.screenshots) ? meta.screenshots.filter(Boolean) : [];
  const needsMatchFlag = g.metadataStatus === 'needs_selection' || (!meta.igdbId && !hasMetaBlock);
  const inPlayNext = (appState.data.playNext || []).includes(g.id);

  dv.innerHTML = `
    <div class="details-topbar">
      <button class="btn ghost-sm" onclick="closeGameDetails()">&larr; Back to ${backLabel}</button>
      <div style="display:flex; gap:7px; flex-wrap:wrap;">
        <button class="btn ghost-sm" onclick="openVault('${g.id}')">&#128190; Saves &amp; Configs</button>
        <button class="btn ghost-sm" onclick="editGame('${g.id}')">&#9998; Edit Game</button>
        <button class="btn danger" style="padding:5px 10px; font-size:11.5px;" onclick="removeGameFromDetails('${g.id}')">Remove from Library</button>
      </div>
    </div>

    <section class="details-hero">
      ${heroImg ? `<img class="details-hero-img" src="${esc(heroImg)}" />` : ''}
      <div class="details-hero-grad"></div>
      <div class="details-hero-body">
        <div class="details-title-row">
          ${g.iconUrl
            ? `<img class="details-icon ${g.iconUrl.includes('library_600x900') ? 'poster' : ''}" src="${esc(g.iconUrl)}" />`
            : (g.logoUrl
              ? `<img class="details-icon wide-thumb" src="${esc(g.logoUrl)}" />`
              : `<div class="details-icon">${esc(g.title.slice(0,2).toUpperCase())}</div>`)}
          <div style="min-width:0; flex:1;">
            <div style="display:flex; align-items:center; gap:8px; flex-wrap:wrap;">
              <h1 class="details-title">${esc(g.title)}</h1>
              <span id="detStatusBadge" class="status-badge ${st.cls}"><span class="s-dot"></span>${st.label}</span>
              ${(upd.updateAvailable && !g.excludeUpdates) ? '<span class="upd-badge">Update Available</span>' : ''}
            </div>
            <div class="details-pills">${tags.join('') || '<span class="tag-pill">PC Game</span>'}</div>
          </div>
        </div>
        <div class="details-actions">
          <span id="detPlayWrap">${playBtn}</span>
          <button class="btn btn-glass-dark" onclick="toggleFavorite('${g.id}', event)">${isFav ? '&#9733; Favorited' : '&#9734; Favorite'}</button>
          <button class="btn btn-glass-dark" onclick="togglePlayNext('${g.id}', 'toggle').then(renderDetailsView)">${inPlayNext ? '&#10003; In Play Next' : '+ Play Next'}</button>
          <button class="btn btn-glass-dark" onclick="openMetadataSearchModal('${g.id}')" title="Search and select exact game metadata on IGDB">${needsMatchFlag ? 'Match Game (IGDB)' : 'Change IGDB Match'}</button>
          <button class="btn btn-glass-dark" onclick="openArtworkModal('${g.id}')" title="Browse SteamGridDB covers, heroes, logos & icons">Choose Artwork</button>
          <button class="btn btn-glass-dark" onclick="refreshGameMetadata('${g.id}')" title="Refresh IGDB metadata while keeping custom settings & artwork">&#8635; Refresh Metadata</button>
          ${heroImg ? `<button class="btn btn-glass-dark" onclick="useCoverAsBg('${esc(heroImg)}')">Use as Background</button>` : ''}
        </div>
      </div>
    </section>

    <section class="details-stats-bar">
      <div class="d-stat-box"><div class="d-stat-lbl">Total Playtime</div><div id="detPlaytime" class="d-stat-val">${fmtHumanDur(g.liveTotal)}</div></div>
      <div class="d-stat-box"><div class="d-stat-lbl">Sessions</div><div id="detSessCount" class="d-stat-val">${g.gameSessions.length}</div></div>
      <div class="d-stat-box"><div class="d-stat-lbl">Last Played</div><div id="detLastPlayed" class="d-stat-val">${fmtLastPlayed(g.lastPlayedIso, g.isRunning)}</div></div>
      <div class="d-stat-box"><div class="d-stat-lbl">Achievements</div><div id="detAchStat" class="d-stat-val">${unlockedCount} / ${achs.length}</div></div>
    </section>

    <div class="details-columns">
      <div style="display:flex; flex-direction:column; gap:14px;">
        ${hasMetaBlock ? `
        <div class="details-panel">
          <h4>
            <span>Game Overview &amp; Metadata</span>
            <span style="display:flex; gap:6px;">
              <button class="btn ghost-sm" style="padding:3px 8px; font-size:11px;" onclick="refreshGameMetadata('${g.id}')">&#8635; Refresh</button>
              <button class="btn ghost-sm" style="padding:3px 8px; font-size:11px;" onclick="openMetadataSearchModal('${g.id}')">Rematch</button>
            </span>
          </h4>
          ${meta.summary ? `<p style="font-size:12.5px; color:var(--text); line-height:1.5; margin:0; white-space:pre-line;">${esc(meta.summary)}</p>` : ''}
          ${metaRows.length ? `
          <div class="meta-kv-grid">
            ${metaRows.map(([k, v]) => `<div class="meta-kv-item"><div class="meta-kv-lbl">${esc(k)}</div><div class="meta-kv-val">${esc(v)}</div></div>`).join('')}
          </div>` : ''}
          ${(meta.websites && meta.websites.length) ? `
          <div style="display:flex; gap:6px; flex-wrap:wrap;">
            ${meta.websites.map(w => `<button class="meta-link-pill" onclick="openExternalSite(decodeURIComponent('${encodeURIComponent(w.url)}'))">${esc(w.label || 'Website')} &#8599;</button>`).join('')}
          </div>` : ''}
        </div>` : (g.metadataStatus === 'needs_selection' ? `
        <div class="details-panel" style="border-color:rgba(245,158,11,0.4);">
          <h4><span>Metadata Match Needed</span><button class="btn primary" style="padding:4px 10px; font-size:11.5px;" onclick="openMetadataSearchModal('${g.id}')">Search IGDB</button></h4>
          <p style="font-size:12px; color:var(--muted); margin:0;">ChronoPlay found multiple or uncertain IGDB candidates for this game and left metadata blank to avoid an incorrect match.</p>
        </div>` : '')}

        ${shots.length ? `
        <div class="details-panel">
          <h4><span>Screenshots</span><span style="font-size:11px; color:var(--dim);">${shots.length} available</span></h4>
          <div class="screenshot-strip">
            ${shots.map(su => `<img class="screenshot-thumb" loading="lazy" src="${esc(su)}" onclick="openScreenshotLightbox(decodeURIComponent('${encodeURIComponent(su)}'))" />`).join('')}
          </div>
        </div>` : ''}

        <div class="details-panel">
          <h4>
            <span>Game Location, Storage &amp; Updates</span>
            <button class="btn ghost-sm" style="padding:3px 8px; font-size:11px;" onclick="checkLibraryUpdates(true, '${g.id}')">Check Updates</button>
          </h4>
          <div class="kv-row"><span class="kv-k">Executable</span><span class="kv-v" style="font-size:11.5px;">${esc(g.launchPath || 'Not configured')}</span></div>
          <div class="kv-row"><span class="kv-k">Install Folder</span><span class="kv-v" style="font-size:11.5px;">${esc(g.installDir || 'Auto-detected on scan')}</span></div>
          <div class="kv-row"><span class="kv-k">Disk Size</span><span class="kv-v" style="font-size:11.5px;">${g.storageBytes ? fmtDiskSize(g.storageBytes) : 'Not scanned yet'}</span></div>
          <div class="kv-row"><span class="kv-k">Update Status</span><span class="kv-v" style="font-size:11.5px; color:${(upd.updateAvailable && !g.excludeUpdates) ? '#fbbf24' : 'var(--text)'};">${g.excludeUpdates ? 'Excluded from update checks' : (upd.updateAvailable ? `Update / patch (${esc(upd.latestVersion || upd.latestDate || 'verified')})` : (upd.installedVersion ? `Up to date (${esc(upd.installedVersion)})` : (upd.status === 'unverified' ? 'Unverified standalone executable' : 'Not checked yet')))}</span></div>
          <div style="display:flex; gap:6px; flex-wrap:wrap;">
            <button class="btn ghost-sm" onclick="locateGame('${g.id}')">${g.exeMissing ? 'Locate Missing .EXE' : 'Change .EXE'}</button>
            <button class="btn ghost-sm" onclick="setGameInstallDir('${g.id}')">Set Install Folder</button>
            ${g.launchPath && !g.launchPath.includes('://') ? `<button class="btn ghost-sm" onclick="openGameFolder('${g.id}')">Open Folder</button>` : ''}
            <button class="btn ghost-sm" onclick="toggleExcludeUpdates('${g.id}')">${g.excludeUpdates ? 'Include Updates' : 'Ignore Updates'}</button>
            ${upd.changelogUrl ? `<button class="btn ghost-sm" onclick="openExternalSite(decodeURIComponent('${encodeURIComponent(upd.changelogUrl)}'))">View Patch Notes &#8599;</button>` : ''}
          </div>
          ${showPerfDet ? `
          <div style="margin-top:6px; padding-top:8px; border-top:1px solid var(--border-glass); font-size:11.5px; color:var(--muted);">
            <strong>Hardware Session Stats:</strong> ${perfStats.samples ? `Avg CPU ${perfStats.avgCpu}% · Avg GPU ${perfStats.avgGpu !== null && perfStats.avgGpu !== undefined ? perfStats.avgGpu + '%' : 'N/A'} · Avg RAM ${perfStats.avgRam}% · ${perfStats.avgFps !== null && perfStats.avgFps !== undefined ? 'Avg ' + perfStats.avgFps + ' FPS' : 'RTSS FPS inactive'}` : 'Launch this game while Performance Integration is enabled to record hardware telemetry.'}
          </div>` : ''}
          <div class="field-label" style="margin-top:4px;">Launch Arguments</div>
          <div class="input-row">
            <input id="detArgs" class="search-input" style="background:var(--input-bg); border:1px solid var(--border-glass); border-radius:9px; padding:7px 10px;" value="${esc(g.launchArgs || '')}" placeholder="e.g., -dx11 -novid --fullscreen" />
            <button class="btn ghost-sm" onclick="saveDetailLaunchArgs('${g.id}')">Save</button>
          </div>
        </div>

        <div class="details-panel">
          <h4>
            <span>Personal Game Notes</span>
            <span style="display:flex; gap:6px;">
              <button id="btnScanNotesOnline" class="btn ghost-sm" onclick="scanGameOnline('${g.id}', true, true)" title="Scan Steam & PCGamingWiki for overview, save/config paths & HD artwork">&#127760; Scan Online</button>
              <button class="btn ghost-sm" onclick="saveDetailNotes('${g.id}')">Save Notes</button>
            </span>
          </h4>
          <div class="note-tabs">
            <button class="note-tab-btn ${activeNoteTab === 'general' ? 'active' : ''}" onclick="switchNoteTab('${g.id}', 'general')">General / Overview</button>
            <button class="note-tab-btn ${activeNoteTab === 'builds' ? 'active' : ''}" onclick="switchNoteTab('${g.id}', 'builds')">Builds</button>
            <button class="note-tab-btn ${activeNoteTab === 'tips' ? 'active' : ''}" onclick="switchNoteTab('${g.id}', 'tips')">Tips &amp; Reminders</button>
            <button class="note-tab-btn ${activeNoteTab === 'story' ? 'active' : ''}" onclick="switchNoteTab('${g.id}', 'story')">Story Notes</button>
          </div>
          <textarea id="detNotes" class="notes-box" placeholder="Store builds, keybinds, tips, reminders, save paths, or story notes...">${esc((g.noteTabs && g.noteTabs[activeNoteTab] !== undefined) ? g.noteTabs[activeNoteTab] : (activeNoteTab === 'general' ? (g.notes || '') : ''))}</textarea>
        </div>

        <div class="details-panel">
          <h4>
            <span>Mod Shortcuts &amp; Folders</span>
            <span style="display:flex; gap:5px;">
              <button class="btn ghost-sm" style="padding:3px 7px; font-size:11px;" onclick="addModLink('${g.id}', 'folder')">+ Mod Folder</button>
              <button class="btn ghost-sm" style="padding:3px 7px; font-size:11px;" onclick="addModLink('${g.id}', 'exe')">+ Mod Manager</button>
              <button class="btn ghost-sm" style="padding:3px 7px; font-size:11px;" onclick="addModLink('${g.id}', 'url')">+ URL</button>
            </span>
          </h4>
          <div style="display:flex; flex-direction:column; gap:6px;">
            ${(g.modLinks && g.modLinks.length) ? g.modLinks.map(m => `
              <div class="mod-row">
                <div style="min-width:0; flex:1;">
                  <div style="font-size:12.5px; font-weight:600; color:var(--text-strong); white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${esc(m.name)}</div>
                  <div style="font-size:11px; color:var(--dim); white-space:nowrap; overflow:hidden; text-overflow:ellipsis;" title="${esc(m.path)}">[${esc((m.kind || 'exe').toUpperCase())}] ${esc(m.path)}</div>
                </div>
                <div style="display:flex; gap:5px; flex-shrink:0;">
                  <button class="btn ghost-sm" style="padding:3px 9px; font-size:11px;" onclick="launchModLink('${g.id}', '${m.id}')">${m.kind === 'folder' ? 'Open' : 'Launch'}</button>
                  <button class="btn ghost-sm" style="padding:3px 7px; font-size:11px;" onclick="deleteModLink('${g.id}', '${m.id}')">&#10005;</button>
                </div>
              </div>`).join('') : '<span style="font-size:12px; color:var(--dim);">Link Vortex/MO2, mod folders, Nexus Mods pages, or custom mod tools.</span>'}
          </div>
        </div>

        <div class="details-panel">
          <h4><span>Personal Achievements</span><span style="font-size:11px; color:var(--dim);">${achs.length ? Math.round((unlockedCount/achs.length)*100) : 0}%</span></h4>
          <div class="input-row">
            <input id="detAchTitle" style="flex:1; background:var(--input-bg); color:var(--text-strong); border:1px solid var(--border-glass); border-radius:9px; padding:7px 10px; font-size:12.5px; user-select:text;" placeholder="New achievement (e.g., Beat Final Boss)..." onkeydown="if(event.key==='Enter'){addPersonalAch('${g.id}');}" />
            <button class="btn primary" style="padding:6px 12px; font-size:12px;" onclick="addPersonalAch('${g.id}')">+ Add</button>
          </div>
          <div id="detAchList" style="display:flex; flex-direction:column; gap:6px;">
            ${achs.length ? achs.map((a, idx) => `
              <div class="ach-row">
                <button class="ach-check ${a.unlocked ? 'done' : ''}" onclick="togglePersonalAch('${g.id}', ${idx})">${a.unlocked ? '&#10003;' : ''}</button>
                <div style="flex:1; min-width:0;">
                  <div style="font-size:12.5px; font-weight:600; color:var(--text-strong); ${a.unlocked ? '' : 'opacity:0.85;'}">${esc(a.title)}</div>
                  ${a.unlockedAt ? `<div style="font-size:11px; color:var(--green);">Unlocked ${esc(a.unlockedAt)}</div>` : ''}
                </div>
                <button class="btn ghost-sm" style="padding:2px 6px;" onclick="deletePersonalAch('${g.id}', ${idx})">&#10005;</button>
              </div>`).join('') : '<span style="font-size:12px; color:var(--dim);">Track personal goals or milestones for any game here.</span>'}
          </div>
        </div>
      </div>

      <div style="display:flex; flex-direction:column; gap:14px;">
        <div class="details-panel">
          <h4><span>Play Statistics</span></h4>
          <div class="kv-row"><span class="kv-k">Total Play Time</span><span class="kv-v">${fmtHumanDur(g.liveTotal)} (${fmtHMS(g.liveTotal)})</span></div>
          <div class="kv-row"><span class="kv-k">Process Name</span><span class="kv-v">${esc(g.exeName || '—')}</span></div>
          <div class="kv-row"><span class="kv-k">Avg Session</span><span class="kv-v">${avgSec ? fmtHumanDur(avgSec) : '—'}</span></div>
          <div class="kv-row"><span class="kv-k">Last Played</span><span class="kv-v">${fmtLastPlayed(g.lastPlayedIso, g.isRunning)}</span></div>
          <div class="kv-row"><span class="kv-k">Added</span><span class="kv-v">${esc(g.addedAt || '—')}</span></div>
          <div class="kv-row"><span class="kv-k">Quick Shortcut</span><span class="kv-v">${esc(shortcutLabel)}</span></div>
        </div>

        <div class="details-panel" style="flex:1;">
          <h4><span>Game Session History</span><span style="font-size:11px; color:var(--dim);">${g.gameSessions.length} total</span></h4>
          <div id="detSessions" style="display:flex; flex-direction:column; gap:6px; max-height:260px; overflow-y:auto;">
            ${g.gameSessions.length ? g.gameSessions.map(sess => {
              const dt = new Date(sess.startTime).toLocaleString(undefined, { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' });
              return `<div class="session-row"><div><div style="font-weight:600;">${dt}</div></div><div class="session-badge">+${fmtHMS(sess.durationSeconds)}</div></div>`;
            }).join('') : '<span style="font-size:12px; color:var(--dim);">No completed sessions recorded for this game yet.</span>'}
          </div>
        </div>
      </div>
    </div>
  `;
}

function updateDetailsLiveParts() {
  const g = getEnrichedGame(selectedGameId);
  if (!g) { closeGameDetails(); return; }
  const pt = document.getElementById('detPlaytime');
  if (pt) pt.textContent = fmtHumanDur(g.liveTotal);
  const lp = document.getElementById('detLastPlayed');
  if (lp) lp.textContent = fmtLastPlayed(g.lastPlayedIso, g.isRunning);
  const sc = document.getElementById('detSessCount');
  if (sc) sc.textContent = g.gameSessions.length;
  const st = getCardStatus(g);
  const badge = document.getElementById('detStatusBadge');
  if (badge) {
    badge.className = `status-badge ${st.cls}`;
    badge.innerHTML = `<span class="s-dot"></span>${st.label}`;
  }
  const pw = document.getElementById('detPlayWrap');
  if (pw) {
    if (g.isRunning) pw.innerHTML = `<button class="btn play play-lg running">Running (${fmtHMS(appState.live.currentSessionSeconds)})</button>`;
    else if (g.exeMissing) pw.innerHTML = `<button class="btn warn-btn play-lg" onclick="locateGame('${g.id}')">&#9888; Locate Missing .EXE</button>`;
    else if (g.launchPath) pw.innerHTML = `<button class="btn play play-lg" onclick="launchGame('${g.id}')">&#9654; Play</button>`;
    else pw.innerHTML = `<button class="btn primary play-lg" onclick="locateGame('${g.id}')">Set Executable</button>`;
  }
}

function selectCollection(col) {
  selectedCollection = col;
  openLibrary();
}

function toggleQuickAdd() {
  const dr = document.getElementById('quickAddDrawer');
  dr.classList.toggle('open');
  if (dr.classList.contains('open')) document.getElementById('qaTitle').focus();
}

async function quickAddBrowse() {
  const res = await fetch('/api/browse-exe', { method: 'POST' });
  const out = await res.json();
  if (out.path) {
    document.getElementById('qaPath').value = out.path;
    if (!document.getElementById('qaTitle').value.trim()) {
      document.getElementById('qaTitle').value = out.suggestedTitle;
    }
  }
}

async function submitQuickAdd() {
  const title = document.getElementById('qaTitle').value.trim();
  const launchPath = document.getElementById('qaPath').value.trim();
  const launchArgs = document.getElementById('qaArgs').value.trim();
  let exe = '';
  if (launchPath && launchPath.toLowerCase().endsWith('.exe')) {
    exe = launchPath.split(/[\\/]/).pop().toLowerCase();
  }
  if (!title || !exe) {
    showToast('Enter a Title and browse to a .exe (or use Full Form).');
    return;
  }
  await fetch('/api/add-game', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ title, exe, launchPath, launchArgs, collections: [] })
  });
  document.getElementById('qaTitle').value = '';
  document.getElementById('qaPath').value = '';
  document.getElementById('qaArgs').value = '';
  document.getElementById('quickAddDrawer').classList.remove('open');
  showToast(`Added "${title}"!`);
  refresh();
}

async function saveDetailLaunchArgs(gameId) {
  const val = document.getElementById('detArgs').value.trim();
  await fetch('/api/save-game-extras', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ gameId, launchArgs: val })
  });
  showToast('Saved launch arguments');
  refresh();
}

function switchNoteTab(gameId, tabKey) {
  const g = (appState.data.games || []).find(x => x.id === gameId);
  const ta = document.getElementById('detNotes');
  if (g && ta) {
    g.noteTabs = g.noteTabs || { general: g.notes || '', builds: '', tips: '', story: '' };
    g.noteTabs[activeNoteTab] = ta.value;
    if (activeNoteTab === 'general') g.notes = ta.value;
  }
  activeNoteTab = tabKey;
  renderDetailsView();
  const scanBtn = document.getElementById('btnScanNotesOnline');
  if (scanBtn) scanBtn.style.display = tabKey === 'general' ? 'inline-flex' : 'none';
}

async function saveDetailNotes(gameId) {
  const g = (appState.data.games || []).find(x => x.id === gameId);
  const val = document.getElementById('detNotes').value;
  const noteTabs = Object.assign({ general: g ? (g.notes || '') : '', builds: '', tips: '', story: '' }, (g && g.noteTabs) || {});
  noteTabs[activeNoteTab] = val;
  await fetch('/api/save-game-extras', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ gameId, noteTabs })
  });
  await refresh(true);
  showToast('Saved game notes', true);
}

async function addModLink(gameId, kind) {
  let path = '';
  let name = '';
  if (kind === 'url') {
    path = prompt('Enter mod page or nexus URL (e.g., https://nexusmods.com/...):');
    if (!path || !path.trim()) return;
    name = prompt('Shortcut label (e.g., Nexus Mods Page):', 'Nexus Mods') || 'Mod Link';
  } else {
    const res = await fetch('/api/mod-pick', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ kind })
    });
    const out = await res.json();
    if (!out.ok || !out.path) return;
    path = out.path;
    name = prompt('Shortcut name:', out.suggestedName || (kind === 'folder' ? 'Mods Folder' : 'Mod Manager')) || out.suggestedName || 'Mod Shortcut';
  }
  let args = '';
  if (kind === 'exe') {
    args = prompt('Optional launch arguments (leave blank if none):', '') || '';
  }
  await fetch('/api/mod-save', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ gameId, action: 'add', name: name.trim(), path: path.trim(), args: args.trim(), kind })
  });
  await refresh(true);
  if (selectedGameId === gameId) renderDetailsView();
  showToast(`Added "${name.trim()}"`, true);
}

async function launchModLink(gameId, modId) {
  const res = await fetch('/api/mod-launch', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ gameId, modId })
  });
  const out = await res.json();
  if (!out.ok) showToast(out.error || 'Could not launch mod shortcut');
}

async function deleteModLink(gameId, modId) {
  await fetch('/api/mod-save', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ gameId, action: 'delete', modId })
  });
  await refresh(true);
  if (selectedGameId === gameId) renderDetailsView();
  showToast('Removed mod shortcut', true);
}

async function scanGameOnline(gameId, updateArt = true, updateNotes = true) {
  if (getSettings().offlineMode) {
    showToast('Offline Mode is enabled in Settings → Library.');
    return;
  }
  const g = (appState.data.games || []).find(x => x.id === gameId);
  if (!g) return;
  const doScan = async () => {
    showToast(updateNotes ? `Scanning Steam & PCGamingWiki for "${g.title}"...` : `Refreshing artwork for "${g.title}"...`);
    const res = await fetch('/api/scan-game-online', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ gameId, updateArt, updateNotes })
    });
    const out = await res.json();
    await refresh(true);
    if (selectedGameId === gameId) renderDetailsView();
    if (out.offline) showToast('Offline Mode is active.');
    else showToast(out.ok ? (updateNotes ? 'Updated game notes & HD artwork!' : 'Updated high-res artwork!') : 'No newer online metadata found.');
  };
  const notesBox = document.getElementById('detNotes');
  if (updateNotes && activeNoteTab === 'general' && notesBox && notesBox.value.trim()) {
    openConfirmModal(
      'Replace General Notes?',
      `Replace General notes for "${g.title}" with freshly scanned online notes (overview, config & save locations)?`,
      'Your Builds, Tips, and Story tabs will not be touched.',
      'Scan & Replace',
      doScan,
      'warn'
    );
    return;
  }
  await doScan();
}

async function addPersonalAch(gameId) {
  const inp = document.getElementById('detAchTitle');
  const title = inp.value.trim();
  if (!title) return;
  const g = (appState.data.games || []).find(x => x.id === gameId);
  if (!g) return;
  const achs = [...(g.achievements || []), { id: 'ach_' + Date.now(), title, unlocked: false, unlockedAt: '' }];
  await fetch('/api/save-game-extras', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ gameId, achievements: achs })
  });
  inp.value = '';
  await refresh();
  renderDetailsView();
}

async function togglePersonalAch(gameId, idx) {
  const g = (appState.data.games || []).find(x => x.id === gameId);
  if (!g) return;
  const achs = [...(g.achievements || [])];
  if (!achs[idx]) return;
  achs[idx] = {
    ...achs[idx],
    unlocked: !achs[idx].unlocked,
    unlockedAt: !achs[idx].unlocked ? new Date().toLocaleDateString() : ''
  };
  await fetch('/api/save-game-extras', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ gameId, achievements: achs })
  });
  await refresh();
  renderDetailsView();
}

async function deletePersonalAch(gameId, idx) {
  const g = (appState.data.games || []).find(x => x.id === gameId);
  if (!g) return;
  const achs = [...(g.achievements || [])];
  achs.splice(idx, 1);
  await fetch('/api/save-game-extras', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ gameId, achievements: achs })
  });
  await refresh();
  renderDetailsView();
}

async function openGameFolder(gameId) {
  const g = (appState.data.games || []).find(x => x.id === gameId);
  if (!g || !g.launchPath) return;
  const res = await fetch('/api/open-folder', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ path: g.launchPath })
  });
  const out = await res.json();
  if (!out.ok) showToast(out.error || 'Could not open folder');
}

async function useCoverAsBg(url) {
  await updateSetting('customBg', url);
  showToast('Set as custom ChronoPlay background!');
}

function removeGameFromDetails(gameId) {
  if (!getSettings().confirmRemove) {
    executeDeleteGame(gameId);
  } else {
    askDeleteGame(gameId);
  }
}

async function toggleFavorite(gameId, evt) {
  if (evt) evt.stopPropagation();
  const res = await fetch('/api/toggle-favorite', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ gameId })
  });
  const out = await res.json();
  if (out.ok) {
    showToast(out.favorite ? 'Added to Favorites' : 'Removed from Favorites');
    refresh();
  }
}

async function promptNewCollection() {
  const name = prompt("Enter new category name (e.g., Cozy Games, Soulslike, Co-Op):");
  if (!name || !name.trim()) return;
  await fetch('/api/add-collection', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ name: name.trim() })
  });
  showToast(`Created category "${name.trim()}"`);
  refresh();
}

async function deleteCollection(name, evt) {
  if (evt) evt.stopPropagation();
  await fetch('/api/delete-collection', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ name })
  });
  if (selectedCollection === name) selectedCollection = 'ALL';
  showToast(`Removed category "${name}"`);
  refresh();
}

function renderScanFolders() {
  const folders = appState.data.scanFolders || [];
  document.getElementById('scanFoldersList').innerHTML = folders.length ? folders.map(f => {
    const enc = encodeURIComponent(f);
    return `
      <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; background:var(--pill-bg); padding:6px 10px; border-radius:8px; font-size:11.5px;">
        <span style="overflow:hidden; text-overflow:ellipsis; white-space:nowrap;" title="${esc(f)}">${esc(f)}</span>
        <button class="btn ghost-sm" style="padding:2px 7px;" onclick="removeScanFolder(decodeURIComponent('${enc}'))">&#10005;</button>
      </div>`;
  }).join('') : '<span style="font-size:11.5px; color:var(--dim);">No extra custom folders added yet.</span>';
}

async function addCustomScanFolder() {
  const res = await fetch('/api/add-scan-folder', { method: 'POST' });
  const out = await res.json();
  if (out.ok) {
    showToast(`Added folder: ${out.folder}`);
    await refresh();
    renderScanFolders();
  }
}

async function removeScanFolder(folder) {
  await fetch('/api/remove-scan-folder', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ folder })
  });
  await refresh();
  renderScanFolders();
}

async function runAutoScan() {
  showToast("Scanning Steam, Epic, GOG & custom game folders...");
  const res = await fetch('/api/auto-scan', { method: 'POST' });
  const out = await res.json();
  await refresh();
  renderScanFolders();

  const summary = document.getElementById('scanSummary');
  const list = document.getElementById('scanManualList');
  const matchWrap = document.getElementById('scanNeedsMatchWrap');
  const matchList = document.getElementById('scanNeedsMatchList');
  const needsMatch = Array.isArray(out.needsMatch) ? out.needsMatch : [];
  summary.textContent = `Automatically added ${out.added.length} game(s) across ${out.scannedRoots.length} folder(s). ${out.manual.length} folder(s) need executable selection${needsMatch.length ? `, ${needsMatch.length} need manual metadata matching` : ''}.`;

  if (matchWrap && matchList) {
    if (needsMatch.length) {
      matchWrap.style.display = 'flex';
      matchList.innerHTML = needsMatch.map(nm => `
        <div class="scan-item" style="flex-direction:row; justify-content:space-between; align-items:center;">
          <div>
            <strong style="font-size:13px;">${esc(nm.title)}</strong>
            <div style="font-size:11px; color:var(--dim);">${esc(nm.exe || '')}</div>
          </div>
          <button class="btn primary" style="padding:4px 10px; font-size:11.5px;" onclick="document.getElementById('scanBackdrop').style.display='none'; openMetadataSearchModal('${esc(nm.gameId)}')">Match Metadata</button>
        </div>`).join('');
    } else {
      matchWrap.style.display = 'none';
      matchList.innerHTML = '';
    }
  }

  if (out.manual.length === 0) {
    list.innerHTML = `<p style="font-size:12.5px; color:var(--green);">All detected game folders were matched automatically!</p>`;
  } else {
    list.innerHTML = out.manual.map(m => {
      const encTitle = encodeURIComponent(m.folderName);
      const candidateBtns = m.candidates.map(c => {
        const encExe = encodeURIComponent(c.exe);
        const encPath = encodeURIComponent(c.path);
        return `<button class="btn ghost-sm" onclick="quickManualAdd(decodeURIComponent('${encTitle}'), decodeURIComponent('${encExe}'), decodeURIComponent('${encPath}'), this)">Use ${esc(c.exe)} (${c.sizeMb} MB)</button>`;
      }).join('');
      return `
        <div class="scan-item">
          <div style="display:flex; justify-content:space-between; align-items:center;">
            <strong style="font-size:13px;">${esc(m.folderName)}</strong>
            <button class="btn primary" style="padding:5px 10px; font-size:11.5px;" onclick="manualPickFromScan(decodeURIComponent('${encTitle}'))">Browse .EXE Manually</button>
          </div>
          <div style="display:flex; flex-wrap:wrap; gap:6px;">${candidateBtns || '<span style="font-size:11px; color:var(--dim);">No obvious .exe found inside top folders</span>'}</div>
        </div>`;
    }).join('');
  }
  document.getElementById('scanBackdrop').style.display = 'grid';
}

async function quickManualAdd(title, exe, launchPath, btnEl) {
  await fetch('/api/add-game', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ title, exe, launchPath, collections: [] })
  });
  btnEl.closest('.scan-item').innerHTML = `<span style="color:var(--green); font-size:12.5px;">&#10003; Added ${esc(title)} (${esc(exe)})</span>`;
  refresh();
}

function manualPickFromScan(folderTitle) {
  document.getElementById('scanBackdrop').style.display = 'none';
  openModal({ title: folderTitle, exeName: '', launchPath: '', collections: [] });
}

async function launchGame(gameId) {
  const res = await fetch('/api/launch', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ gameId })
  });
  const out = await res.json();
  showToast(out.ok ? `Launching ${out.title}...` : `Launch failed: ${out.error}`);
}

async function locateGame(gameId) {
  const res = await fetch('/api/locate-game', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ gameId })
  });
  const out = await res.json();
  if (out.ok) {
    showToast(`Located ${out.title} (${out.exe})`);
    await refresh();
    if (selectedGameId === gameId) renderDetailsView();
  }
}

async function toggleBlur() {
  await fetch('/api/toggle-blur', { method: 'POST' });
  await refresh();
  if (document.getElementById('settingsView').classList.contains('open')) renderSettingsUI();
}

function renderModalCollections() {
  const cols = appState.data.collections || [];
  document.getElementById('modalCollections').innerHTML = cols.map(c => {
    const active = modalSelectedCols.includes(c);
    const enc = encodeURIComponent(c);
    return `<div class="col-chip ${active ? 'selected' : ''}" onclick="toggleModalCol(decodeURIComponent('${enc}'))">${active ? '✓ ' : '+ '}${esc(c)}</div>`;
  }).join('');
}

function toggleModalCol(c) {
  if (modalSelectedCols.includes(c)) modalSelectedCols = modalSelectedCols.filter(x => x !== c);
  else modalSelectedCols.push(c);
  renderModalCollections();
}

async function addInlineCategory() {
  const inp = document.getElementById('inpNewCat');
  const name = inp.value.trim();
  if (!name) return;
  await fetch('/api/add-collection', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ name })
  });
  if (!modalSelectedCols.includes(name)) modalSelectedCols.push(name);
  inp.value = '';
  await refresh();
  renderModalCollections();
}

function updateMediaPreviews() {
  const logoVal = document.getElementById('inpLogo').value.trim();
  const bannerVal = document.getElementById('inpBanner').value.trim();
  const iconVal = document.getElementById('inpIcon').value.trim();
  const cp = document.getElementById('coverPreview');
  const bp = document.getElementById('bannerPreview');
  const ip = document.getElementById('iconPreview');
  if (logoVal) { cp.src = logoVal; cp.style.display = 'block'; } else { cp.style.display = 'none'; }
  if (bannerVal) { bp.src = bannerVal; bp.style.display = 'block'; } else { bp.style.display = 'none'; }
  if (iconVal) { ip.src = iconVal; ip.style.display = 'block'; } else { ip.style.display = 'none'; }
}

let modalCustomArt = { logo: false, banner: false, icon: false };

function markModalCustomArt(slot) {
  if (slot === 'logo' || slot === 'banner' || slot === 'icon') {
    modalCustomArt[slot] = true;
  }
}

async function browseImage(kind) {
  const res = await fetch('/api/browse-image', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ kind })
  });
  const out = await res.json();
  if (out.ok && out.url) {
    if (kind === 'icon') {
      document.getElementById('inpIcon').value = out.url;
      modalCustomArt.icon = true;
    } else if (kind === 'banner') {
      document.getElementById('inpBanner').value = out.url;
      modalCustomArt.banner = true;
    } else {
      document.getElementById('inpLogo').value = out.url;
      modalCustomArt.logo = true;
    }
    updateMediaPreviews();
  }
}

async function autoFetchCover() {
  const title = document.getElementById('inpTitle').value.trim();
  if (!title) { showToast('Enter a Game Title first.'); return; }
  showToast(`Fetching cover & metadata for "${title}"...`);
  const res = await fetch('/api/fetch-cover', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ title })
  });
  const out = await res.json();
  if (out.ok) {
    if (out.logoUrl && !modalCustomArt.logo) document.getElementById('inpLogo').value = out.logoUrl;
    if (out.bannerUrl && !modalCustomArt.banner) document.getElementById('inpBanner').value = out.bannerUrl;
    if (out.iconUrl && !modalCustomArt.icon && !document.getElementById('inpIcon').value.trim()) {
      document.getElementById('inpIcon').value = out.iconUrl;
    }
    if (out.genre && !document.getElementById('inpGenre').value.trim()) {
      document.getElementById('inpGenre').value = out.genre;
    }
    updateMediaPreviews();
    showToast('Updated cover, hero banner & metadata!');
  } else {
    showToast('No match found for that title.');
  }
}

function searchIgdbFromModal() {
  const title = document.getElementById('inpTitle').value.trim();
  if (editingGameId) {
    closeModal();
    openMetadataSearchModal(editingGameId, title);
  } else {
    showToast('Save the game entry first, or use Search IGDB on the details page right after saving.');
  }
}

function openArtworkFromModal() {
  if (editingGameId) {
    const id = editingGameId;
    closeModal();
    openArtworkModal(id);
  }
}

function openModal(prefill = null) {
  editingGameId = prefill?.id || null;
  modalCustomArt = Object.assign({ logo: false, banner: false, icon: false }, prefill?.customArt || {});
  document.getElementById('modalHeading').textContent = editingGameId ? `Edit ${prefill.title}` : (prefill ? `Configure ${prefill.title}` : 'Add Game to Launcher');
  document.getElementById('modalMissingWarn').style.display = prefill?.exeMissing ? 'block' : 'none';
  document.getElementById('inpPath').value = prefill?.launchPath || '';
  document.getElementById('inpArgs').value = prefill?.launchArgs || '';
  document.getElementById('inpTitle').value = prefill?.title || '';
  document.getElementById('inpExe').value = prefill?.exeName || '';
  document.getElementById('inpGenre').value = prefill?.genre || '';
  const stEl = document.getElementById('inpStatus');
  if (stEl) stEl.value = prefill?.status || 'Unset';
  const tgEl = document.getElementById('inpTags');
  if (tgEl) tgEl.value = Array.isArray(prefill?.tags) ? prefill.tags.join(', ') : '';
  document.getElementById('inpLogo').value = prefill?.logoUrl || '';
  document.getElementById('inpBanner').value = prefill?.bannerUrl || '';
  document.getElementById('inpIcon').value = prefill?.iconUrl || '';
  document.getElementById('inpNewCat').value = '';
  document.getElementById('modalDeleteBtn').style.display = editingGameId ? 'inline-flex' : 'none';
  const artBtn = document.getElementById('btnModalArtPicker');
  if (artBtn) artBtn.style.display = editingGameId ? 'inline-flex' : 'none';
  modalSelectedCols = [...(prefill?.collections || [])];
  renderModalCollections();
  updateMediaPreviews();
  document.getElementById('modalBackdrop').style.display = 'grid';
}
function closeModal() {
  editingGameId = null;
  document.getElementById('modalBackdrop').style.display = 'none';
}

function editGame(gameId) {
  const g = (appState.data.games || []).find(x => x.id === gameId);
  if (g) openModal(g);
}

function deleteFromEditModal() {
  const id = editingGameId;
  if (!id) return;
  closeModal();
  askDeleteGame(id);
}

function openConfirmModal(title, message, subtext, btnText, onConfirm, variant = 'danger') {
  pendingConfirmAction = onConfirm;
  const titleEl = document.getElementById('confirmModalTitle');
  const btnEl = document.getElementById('confirmDeleteBtn');
  titleEl.textContent = title;
  titleEl.style.color = variant === 'warn' ? 'var(--amber)' : 'var(--red)';
  document.getElementById('deleteConfirmText').textContent = message;
  document.getElementById('confirmSubText').textContent = subtext || '';
  btnEl.textContent = btnText || 'Confirm';
  btnEl.className = variant === 'warn' ? 'btn primary' : 'btn danger';
  document.getElementById('deleteBackdrop').style.display = 'grid';
}

function askDeleteGame(gameId) {
  const g = (appState.data.games || []).find(x => x.id === gameId);
  if (!g) return;
  if (!getSettings().confirmRemove) {
    executeDeleteGame(gameId);
    return;
  }
  openConfirmModal(
    'Remove Game',
    `Remove "${g.title}" from ChronoPlay? This will delete its library entry, recorded playtime sessions, and Config Vault snapshots.`,
    'Your actual game installation files on disk will not be affected.',
    'Remove',
    () => executeDeleteGame(gameId)
  );
}

function askClearSessions() {
  const act = () => executeClearSessions();
  if (!getSettings().confirmRemove) {
    act();
    return;
  }
  openConfirmModal(
    'Clear Session History',
    'Clear all recorded playtime counters and session history across every game?',
    'Your library games, custom categories, and settings will be preserved.',
    'Clear History',
    act
  );
}

function askResetAll() {
  openConfirmModal(
    'Reset All Library Data',
    'Remove ALL games, session logs, Quick Launch pins, and custom categories?',
    'This cannot be undone unless you saved a JSON backup.',
    'Reset Everything',
    () => executeResetAll()
  );
}

function closeDeleteModal() {
  pendingConfirmAction = null;
  document.getElementById('deleteBackdrop').style.display = 'none';
}

async function runConfirmAction() {
  const fn = pendingConfirmAction;
  closeDeleteModal();
  if (typeof fn === 'function') await fn();
}

async function executeDeleteGame(gameId) {
  if (!gameId) return;
  const res = await fetch('/api/delete-game', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ gameId })
  });
  const out = await res.json();
  selectedIds.delete(gameId);
  if (activeVaultGameId === gameId) {
    activeVaultGameId = null;
    document.getElementById('vaultBackdrop').style.display = 'none';
  }
  if (selectedGameId === gameId) {
    closeGameDetails();
  }
  if (out.ok) {
    await refresh(true);
    showToast(`Removed "${out.title}" from library`, true);
  } else {
    showToast(out.error || 'Failed to delete game');
  }
}

async function executeClearSessions() {
  const res = await fetch('/api/clear-sessions', { method: 'POST' });
  const out = await res.json();
  if (out.ok) {
    await refresh(true);
    showToast('Cleared session history and playtime counters.', true);
  }
}

async function executeResetAll() {
  const res = await fetch('/api/reset-data', { method: 'POST' });
  const out = await res.json();
  if (out.ok) {
    selectedIds.clear();
    selectedCollection = 'ALL';
    if (selectedGameId) closeGameDetails();
    await refresh(true);
    showToast('All library data has been reset.', true);
  }
}

async function browseExe() {
  const res = await fetch('/api/browse-exe', { method: 'POST' });
  const out = await res.json();
  if (out.path) {
    document.getElementById('inpPath').value = out.path;
    document.getElementById('inpExe').value = out.exe;
    document.getElementById('modalMissingWarn').style.display = 'none';
    if (!document.getElementById('inpTitle').value.trim()) {
      document.getElementById('inpTitle').value = out.suggestedTitle;
    }
  }
}

async function saveNewGame() {
  const launchPath = document.getElementById('inpPath').value.trim();
  const launchArgs = document.getElementById('inpArgs').value.trim();
  const title = document.getElementById('inpTitle').value.trim();
  let exe = document.getElementById('inpExe').value.trim().toLowerCase();
  const genre = document.getElementById('inpGenre').value.trim();
  const statusVal = (document.getElementById('inpStatus') && document.getElementById('inpStatus').value) || 'Unset';
  const tagsRaw = (document.getElementById('inpTags') && document.getElementById('inpTags').value) || '';
  const tagsArr = tagsRaw.split(',').map(x => x.trim()).filter(Boolean);
  const logoUrl = document.getElementById('inpLogo').value.trim();
  const bannerUrl = document.getElementById('inpBanner').value.trim();
  const iconUrl = document.getElementById('inpIcon').value.trim();

  if (!exe && launchPath && launchPath.toLowerCase().endsWith('.exe')) {
    exe = launchPath.split(/[\\/]/).pop().toLowerCase();
  }
  if (!title || !exe) {
    showToast('Please enter both a Title and .EXE name.');
    return;
  }

  const res = await fetch('/api/add-game', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      gameId: editingGameId,
      title,
      exe,
      launchPath,
      launchArgs,
      genre,
      status: statusVal,
      tags: tagsArr,
      logoUrl,
      bannerUrl,
      iconUrl,
      customArt: modalCustomArt,
      collections: modalSelectedCols
    })
  });
  const out = await res.json();
  closeModal();
  await refresh(true);
  if (out && out.metadataStatus === 'needs_selection' && out.gameId) {
    showToast(`Added ${title} — multiple IGDB matches found, please confirm match.`);
    openMetadataSearchModal(out.gameId, title);
  } else {
    showToast(`Saved ${title}!`, true);
  }
  if (selectedGameId) renderDetailsView();
}

// SAVE & CONFIG BACKUP MANAGER
function openVault(gameId) {
  activeVaultGameId = gameId;
  const lbl = document.getElementById('vaultBackupLabel');
  if (lbl) lbl.value = '';
  renderVaultModal();
  document.getElementById('vaultBackdrop').style.display = 'grid';
}

function fmtBytesShort(b) {
  b = Number(b || 0);
  if (b >= 1048576) return (b / 1048576).toFixed(1) + ' MB';
  if (b >= 1024) return Math.round(b / 1024) + ' KB';
  return b + ' B';
}

function renderVaultModal() {
  const g = (appState.data.games || []).find(x => x.id === activeVaultGameId);
  if (!g) return;
  document.getElementById('vaultTitle').textContent = `Save & Config Backup — ${g.title}`;
  document.getElementById('vaultLastBackup').textContent = g.lastBackup ? `Last backup: ${g.lastBackup}` : 'No backup created yet';
  const paths = g.configPaths || [];
  document.getElementById('vaultPathList').innerHTML = paths.length ? paths.map((p, i) => `
    <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; background:var(--pill-bg); padding:7px 10px; border-radius:8px; font-size:11.5px;">
      <span style="overflow:hidden; text-overflow:ellipsis; white-space:nowrap;" title="${esc(p)}">${esc(p)}</span>
      <button class="btn ghost-sm" style="padding:2px 7px;" onclick="removeVaultPath(${i})">&#10005;</button>
    </div>`).join('') : '<p style="font-size:12px; color:var(--dim);">No save folders or config files linked yet.</p>';

  const hist = g.backupHistory || [];
  const histEl = document.getElementById('vaultHistoryList');
  if (histEl) {
    histEl.innerHTML = hist.length ? hist.map(h => `
      <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; background:var(--glass-card); border:1px solid var(--border-glass); padding:7px 10px; border-radius:9px;">
        <div style="min-width:0; flex:1;">
          <div style="font-size:12px; font-weight:600; color:var(--text-strong); white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${esc(h.label || 'Backup')}</div>
          <div style="font-size:11px; color:var(--dim);">${esc(h.timestamp)} &bull; ${h.fileCount} item(s) &bull; ${fmtBytesShort(h.sizeBytes)}</div>
        </div>
        <div style="display:flex; gap:5px; flex-shrink:0;">
          <button class="btn ghost-sm" style="padding:3px 8px; font-size:11px;" onclick="runVaultAction('restore', '${h.id}')">Restore</button>
          <button class="btn ghost-sm" style="padding:3px 7px; font-size:11px;" onclick="runVaultAction('delete-backup', '${h.id}')">&#10005;</button>
        </div>
      </div>`).join('') : '<span style="font-size:11.5px; color:var(--dim);">No backup snapshots yet. Link save/config paths and click Backup Now.</span>';
  }
}

async function addVaultTarget(kind) {
  const res = await fetch('/api/vault-pick', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ gameId: activeVaultGameId, kind })
  });
  const out = await res.json();
  if (out.ok) {
    await refresh(true);
    renderVaultModal();
  }
}

async function removeVaultPath(index) {
  await fetch('/api/vault-remove', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ gameId: activeVaultGameId, index })
  });
  await refresh(true);
  renderVaultModal();
}

async function runVaultAction(action, backupId = '') {
  const lblEl = document.getElementById('vaultBackupLabel');
  const label = (action === 'backup' && lblEl) ? lblEl.value.trim() : '';
  const res = await fetch('/api/vault-sync', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ gameId: activeVaultGameId, action, backupId, label })
  });
  const out = await res.json();
  if (action === 'backup' && out.ok && lblEl) lblEl.value = '';
  await refresh(true);
  renderVaultModal();
  showToast(out.message);
}

async function exportData(format) {
  const res = await fetch('/api/export', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ format })
  });
  const out = await res.json();
  if (out.ok) showToast(`Exported to ${out.path}`);
}

function askOpenGithub() {
  document.getElementById('linkBackdrop').style.display = 'grid';
}
function closeLinkModal() {
  document.getElementById('linkBackdrop').style.display = 'none';
}
async function confirmOpenGithub() {
  closeLinkModal();
  const res = await fetch('/api/open-url', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ url: 'https://github.com/KingPlutoRequiem' })
  });
  const out = await res.json();
  if (out.ok) showToast('Opening GitHub in your browser...');
  else showToast('Could not open browser.');
}

// ==========================================
// SETTINGS PAGE & QUICK LAUNCH & CONTEXT MENU & BULK & DROP & SHORTCUTS
// ==========================================
function openSettings(tab = 'appearance') {
  selectedGameId = null;
  hideAllMainViews();
  document.getElementById('settingsView').classList.add('open');
  renderFromCache();
  switchSettingsTab(tab);
  renderSettingsUI();
}

function closeSettings() {
  document.getElementById('settingsView').classList.remove('open');
  if (selectedGameId) {
    document.getElementById('gameDetailsView').classList.add('open');
    renderFromCache();
  } else if (lastMainView === 'home') {
    openHome();
  } else if (lastMainView === 'stats') {
    openStatistics(statsActiveTab);
  } else if (lastMainView === 'timeline') {
    openTimeline(timelineRange);
  } else if (lastMainView === 'storage') {
    openStorage();
  } else if (lastMainView === 'profile') {
    openProfile();
  } else {
    openLibrary();
  }
}

function switchSettingsTab(tab) {
  document.querySelectorAll('.settings-nav-btn').forEach(b => b.classList.toggle('active', b.dataset.tab === tab));
  document.querySelectorAll('.settings-pane').forEach(p => p.classList.toggle('active', p.id === `stab-${tab}`));
}

function _setInputIfIdle(id, val) {
  const el = document.getElementById(id);
  if (el && document.activeElement !== el) el.value = val;
}

function renderSettingsUI() {
  const s = getSettings();
  const active = document.activeElement;
  document.getElementById('setUiStyle').value = s.uiStyle || 'desktop';
  document.getElementById('setThemeSelect').value = appState.data.theme || 'indigo';
  document.getElementById('setAccentPicker').value = s.accentColor || (s.uiStyle === 'glass' ? '#7c6cf6' : '#5e6ad2');

  const fontSel = document.getElementById('setFontSelect');
  if (fontSel && active !== fontSel) {
    const imported = s.importedFonts || [];
    let opts = FONT_PRESETS.map(f => `<option value="${f.id}">${esc(f.label)}</option>`).join('');
    if (imported.length) {
      opts += `<optgroup label="Imported Fonts">${imported.map(f => `<option value="custom:${esc(f.file)}">${esc(f.name)} (Custom)</option>`).join('')}</optgroup>`;
    }
    fontSel.innerHTML = opts;
    fontSel.value = s.fontFamily || 'system';
    const remBtn = document.getElementById('btnRemoveFont');
    if (remBtn) remBtn.style.display = (s.fontFamily || '').startsWith('custom:') ? 'inline-flex' : 'none';
  }
  _setInputIfIdle('setBgInput', s.customBg || '');
  _setInputIfIdle('setBgBlur', s.bgBlur ?? 18);
  document.getElementById('lblBgBlur').textContent = s.bgBlur ?? 18;
  const dimPct = Math.round((s.bgDim ?? 0.45) * 100);
  _setInputIfIdle('setBgDim', dimPct);
  document.getElementById('lblBgDim').textContent = dimPct;
  document.getElementById('setCardStyle').value = s.cardStyle || 'rounded';
  document.getElementById('setCardSize').value = s.cardSize || 'auto';
  document.getElementById('setShelvesBtn').textContent = s.showShelves ? 'ON' : 'OFF';
  const denSel = document.getElementById('setUiDensity');
  if (denSel) denSel.value = s.uiDensity || 'comfortable';
  const brdSel = document.getElementById('setBorderIntensity');
  if (brdSel) brdSel.value = s.borderIntensity || 'default';
  const animSel = document.getElementById('setAnimationLevel');
  if (animSel) animSel.value = s.animationLevel || 'full';
  const dfSel = document.getElementById('setDefaultFilter');
  if (dfSel) dfSel.value = s.defaultFilter || 'all';
  const cPt = document.getElementById('chkCardPlaytime'); if (cPt) cPt.checked = s.cardShowPlaytime !== false;
  const cGn = document.getElementById('chkCardGenre'); if (cGn) cGn.checked = s.cardShowGenre !== false;
  const cSt = document.getElementById('chkCardStatus'); if (cSt) cSt.checked = s.cardShowStatus !== false;
  const cFv = document.getElementById('chkCardFav'); if (cFv) cFv.checked = s.cardShowFav !== false;
  const cUp = document.getElementById('chkCardUpdates'); if (cUp) cUp.checked = s.cardShowUpdates !== false;
  const profWrap = document.getElementById('settingsProfileContainer');
  if (typeof renderSettingsProfilePane === 'function' && (!profWrap || !active || !profWrap.contains(active))) {
    renderSettingsProfilePane();
  }

  document.getElementById('setViewMode').value = s.viewMode || 'grid';
  document.getElementById('setDefaultSort').value = s.defaultSort || 'recent';
  document.getElementById('setAutoMetaBtn').textContent = s.autoFetchMeta ? 'ON' : 'OFF';
  const igdbBtn = document.getElementById('setIgdbBtn');
  if (igdbBtn) igdbBtn.textContent = s.enableIgdbMeta !== false ? 'IGDB: ON' : 'IGDB: OFF';
  const sgdbBtn = document.getElementById('setSgdbBtn');
  if (sgdbBtn) sgdbBtn.textContent = s.enableSgdbArt !== false ? 'SGDB: ON' : 'SGDB: OFF';
  renderMetadataStatusChips();
  document.getElementById('setOfflineBtn').textContent = s.offlineMode ? 'ON' : 'OFF';
  const missingCnt = (appState.data.games || []).filter(g => g.launchPath && g.exeMissing).length;
  document.getElementById('setBrokenBtn').textContent = `Check Missing (${missingCnt})`;

  document.getElementById('setTrackingBtn').textContent = s.trackingEnabled !== false ? 'ON' : 'OFF';
  document.getElementById('setBlurBtn').textContent = appState.live.pauseOnBlur ? 'ON' : 'OFF';
  _setInputIfIdle('setMinSession', String(s.minSessionSeconds || 5));
  document.getElementById('setPerfDashBtn').textContent = s.showPerfMonitor ? 'ON' : 'OFF';
  const xpBtn = document.getElementById('setXpEnabledBtn');
  if (xpBtn) xpBtn.textContent = s.xpEnabled !== false ? 'ON' : 'OFF';
  _setInputIfIdle('setXpRate', String(s.xpPerMinute ?? 1));
  _setInputIfIdle('setLevelBaseXp', String(s.levelBaseXp ?? 100));
  _setInputIfIdle('setStreakMin', String(s.streakMinMinutes ?? 5));
  const th = Object.assign({ bronze: 1, silver: 10, gold: 25, platinum: 50, diamond: 100 }, s.masteryThresholds || {});
  _setInputIfIdle('inpTierBronze', th.bronze);
  _setInputIfIdle('inpTierSilver', th.silver);
  _setInputIfIdle('inpTierGold', th.gold);
  _setInputIfIdle('inpTierPlatinum', th.platinum);
  _setInputIfIdle('inpTierDiamond', th.diamond);

  _setInputIfIdle('setDefaultArgs', s.defaultLaunchArgs || '');
  document.getElementById('setShortcutsBtn').textContent = s.quickShortcuts ? 'ON' : 'OFF';

  document.getElementById('setStartupBtn').textContent = s.runOnStartup ? 'ON' : 'OFF';
  document.getElementById('setTrayBtn').textContent = s.minimizeToTray ? 'ON' : 'OFF';
  document.getElementById('setPerfModeBtn').textContent = s.performanceMode !== false ? 'ON' : 'OFF';
  document.getElementById('setAutoMinBtn').textContent = s.autoMinimizeOnLaunch ? 'ON' : 'OFF';
  document.getElementById('setConfirmRemoveBtn').textContent = s.confirmRemove ? 'ON' : 'OFF';
  const updBtn = document.getElementById('setAutoUpdatesBtn');
  if (updBtn) updBtn.textContent = s.autoCheckUpdates ? 'ON' : 'OFF';
  _setInputIfIdle('setUpdateHours', String(s.updateCheckHours || 24));
  const piBtn = document.getElementById('setPerfIntegBtn');
  if (piBtn) piBtn.textContent = s.enablePerfIntegration ? 'ON' : 'OFF';
  const rtssBtn = document.getElementById('setPerfRtssBtn');
  if (rtssBtn) rtssBtn.textContent = `RTSS: ${s.perfIncludeRtss ? 'ON' : 'OFF'}`;
  const rtssLbl = document.getElementById('setRtssStatus');
  if (rtssLbl) {
    const p = appState.perf || {};
    rtssLbl.textContent = !s.enablePerfIntegration ? 'Disabled' : (!s.perfIncludeRtss ? 'RTSS off' : (p.rtssRunning ? 'RTSS Detected' : 'RTSS Not Running'));
  }
  const cmpBtn = document.getElementById('setCompactBtn');
  if (cmpBtn) cmpBtn.textContent = s.compactMode ? 'ON' : 'OFF';
  const neBtn = document.getElementById('setNotifEnabledBtn');
  if (neBtn) neBtn.textContent = s.notifEnabled !== false ? 'ON' : 'OFF';
  const ndBtn = document.getElementById('setNotifDesktopBtn');
  if (ndBtn) ndBtn.textContent = `Desktop: ${s.notifDesktop ? 'ON' : 'OFF'}`;
  const ncats = s.notifCategories || {};
  [['setNotifCatUpdates', 'updates', 'Updates'], ['setNotifCatAch', 'achievements', 'Achievements'], ['setNotifCatBackups', 'backups', 'Backups'], ['setNotifCatLibrary', 'library', 'Library']].forEach(([elId, key, lbl]) => {
    const el = document.getElementById(elId);
    if (el) el.textContent = `${lbl}: ${ncats[key] !== false ? 'ON' : 'OFF'}`;
  });
  const gpBtn = document.getElementById('setGamepadBtn');
  if (gpBtn) gpBtn.textContent = s.gamepadEnabled !== false ? 'ON' : 'OFF';
  if (typeof refreshGamepadSettingsUI === 'function') refreshGamepadSettingsUI();

  const folders = appState.data.scanFolders || [];
  document.getElementById('settingsScanFolders').innerHTML = folders.length ? folders.map(f => {
    const enc = encodeURIComponent(f);
    return `
      <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; background:var(--pill-bg); padding:6px 10px; border-radius:8px; font-size:11.5px;">
        <span style="overflow:hidden; text-overflow:ellipsis; white-space:nowrap;" title="${esc(f)}">${esc(f)}</span>
        <button class="btn ghost-sm" style="padding:2px 7px;" onclick="removeScanFolder(decodeURIComponent('${enc}'))">&#10005;</button>
      </div>`;
  }).join('') : '<span style="font-size:12px; color:var(--dim);">No extra custom folders added yet.</span>';

  const games = appState.data.games || [];
  document.getElementById('settingsExeList').innerHTML = games.length ? games.map(g => `
    <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; background:var(--pill-bg); padding:7px 10px; border-radius:9px;">
      <div style="min-width:0; flex:1;">
        <div style="font-size:12.5px; font-weight:600; color:var(--text-strong); white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${esc(g.title)}</div>
        <div style="font-size:11px; color:${g.exeMissing ? 'var(--red)' : 'var(--dim)'}; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;" title="${esc(g.launchPath || '')}">
          ${g.exeMissing ? 'Missing: ' : ''}${esc(g.launchPath || g.exeName || 'No executable set')}${g.launchArgs ? ' (' + esc(g.launchArgs) + ')' : ''}
        </div>
      </div>
      <div style="display:flex; gap:5px; flex-shrink:0;">
        <button class="btn ghost-sm" style="padding:3px 8px; font-size:11px;" onclick="locateGame('${g.id}')">Change .exe</button>
        <button class="btn ghost-sm" style="padding:3px 8px; font-size:11px;" onclick="editGame('${g.id}')">Edit</button>
      </div>
    </div>`).join('') : '<span style="font-size:12px; color:var(--dim);">No games added yet.</span>';
}

async function fetchMissingMetadata() {
  if (getSettings().offlineMode) {
    showToast('Offline Mode is enabled in Settings.');
    return;
  }
  showToast('Checking missing IGDB metadata & SteamGridDB artwork...');
  const out = await apiPost('/api/fetch-missing-metadata', {});
  if (out && out.ok) {
    const extra = (out.needsMatch && out.needsMatch.length) ? ` (${out.needsMatch.length} need manual match)` : '';
    showToast(`Updated metadata/artwork for ${out.updated} game(s)${extra}.`);
    await refresh(true);
  } else if (out && out.error) {
    showToast(out.error);
  }
}

function renderMetadataStatusChips() {
  const st = appState.metadataStatus || {};
  const chips = document.getElementById('metaProviderChips');
  if (!chips) return;
  const igdbCls = st.igdbLastError ? 'err' : (st.igdbConfigured ? 'ok' : 'warn');
  const igdbTxt = st.igdbConfigured
    ? `IGDB: Connected (${st.igdbClientIdPreview || st.igdbSource})`
    : 'IGDB: Not Configured';
  const sgdbCls = st.sgdbLastError ? 'err' : (st.sgdbConfigured ? 'ok' : 'warn');
  const sgdbTxt = st.sgdbConfigured
    ? `SteamGridDB: Connected (${st.sgdbKeyPreview || st.sgdbSource})`
    : 'SteamGridDB: Not Configured';
  const cacheTxt = `Cache: ${st.cacheEntries || 0} entries`;
  chips.innerHTML = `
    <span class="status-chip ${igdbCls}" title="${esc(st.igdbLastError || '')}">${esc(igdbTxt)}</span>
    <span class="status-chip ${sgdbCls}" title="${esc(st.sgdbLastError || '')}">${esc(sgdbTxt)}</span>
    <span class="status-chip">${esc(cacheTxt)}</span>
  `;
  const sum = document.getElementById('metaProviderSummary');
  if (sum && (st.igdbLastError || st.sgdbLastError)) {
    sum.textContent = st.igdbLastError || st.sgdbLastError;
  } else if (sum) {
    sum.textContent = 'Credentials stay local in AppData (%LOCALAPPDATA%\\ChronoPlay\\api_credentials.json)';
  }
}

function toggleCredDrawer(forceState = null) {
  const el = document.getElementById('credDrawer');
  if (!el) return;
  const show = forceState !== null ? forceState : (el.style.display !== 'flex');
  el.style.display = show ? 'flex' : 'none';
}

async function saveMetadataCredentials() {
  const igdbClientId = document.getElementById('inpIgdbId').value.trim();
  const igdbClientSecret = document.getElementById('inpIgdbSecret').value.trim();
  const steamgriddbApiKey = document.getElementById('inpSgdbKey').value.trim();
  const res = await fetch('/api/metadata-credentials', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ igdbClientId, igdbClientSecret, steamgriddbApiKey })
  });
  const out = await res.json();
  if (out.ok) {
    appState.metadataStatus = out.metadataStatus;
    document.getElementById('inpIgdbId').value = '';
    document.getElementById('inpIgdbSecret').value = '';
    document.getElementById('inpSgdbKey').value = '';
    renderMetadataStatusChips();
    showToast('Saved local API credentials securely.');
  }
}

async function clearServiceCred(which) {
  const body = which === 'igdb' ? { clearIgdb: true } : { clearSgdb: true };
  const res = await fetch('/api/metadata-credentials', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body)
  });
  const out = await res.json();
  if (out.ok) {
    appState.metadataStatus = out.metadataStatus;
    renderMetadataStatusChips();
    showToast(`Cleared ${which === 'igdb' ? 'IGDB' : 'SteamGridDB'} saved credentials.`);
  }
}

async function testMetadataConnections() {
  showToast('Testing IGDB & SteamGridDB connections...');
  const res = await fetch('/api/metadata-test', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' });
  const out = await res.json();
  if (out.metadataStatus) {
    appState.metadataStatus = out.metadataStatus;
    renderMetadataStatusChips();
  }
  const parts = [];
  parts.push(out.igdbOk ? 'IGDB OK' : `IGDB: ${out.igdbError || 'failed'}`);
  parts.push(out.sgdbOk ? 'SteamGridDB OK' : `SteamGridDB: ${out.sgdbError || 'failed'}`);
  showToast(parts.join(' | '));
}

async function clearMetadataCache() {
  const res = await fetch('/api/metadata-clear-cache', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' });
  const out = await res.json();
  if (out.ok) {
    appState.metadataStatus = out.metadataStatus;
    renderMetadataStatusChips();
    showToast('Cleared local IGDB & SteamGridDB metadata cache.');
  }
}

function openExternalSite(url) {
  if (!url) return;
  fetch('/api/open-url', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ url })
  });
}

function openScreenshotLightbox(url) {
  const img = document.getElementById('shotLightboxImg');
  if (img) img.src = url;
  document.getElementById('shotLightboxBackdrop').style.display = 'grid';
}

// --- IGDB METADATA SEARCH & SELECTION CONTROLLER ---
let metaModalGameId = null;
let metaSearchResults = [];
let metaSelectedIndex = -1;

function openMetadataSearchModal(gameId, initialQuery = '') {
  metaModalGameId = gameId;
  metaSearchResults = [];
  metaSelectedIndex = -1;
  const g = (appState.data.games || []).find(x => x.id === gameId);
  const query = initialQuery || (g ? g.title : '');
  document.getElementById('metaSearchInput').value = query;
  document.getElementById('metaSearchSub').textContent = g ? `Target library entry: ${g.title}` : 'Search IGDB database';
  document.getElementById('metaSearchError').style.display = 'none';
  document.getElementById('metaSearchList').innerHTML = '<div style="font-size:12px; color:var(--dim); padding:8px;">Searching IGDB...</div>';
  document.getElementById('metaPreviewPane').innerHTML = '<div style="font-size:12.5px; color:var(--dim);">Select a match from the list to inspect metadata.</div>';
  document.getElementById('btnMetaApply').disabled = true;
  document.getElementById('metaSearchBackdrop').style.display = 'grid';
  if (query) runMetadataSearch(false);
}

function closeMetadataSearchModal() {
  metaModalGameId = null;
  document.getElementById('metaSearchBackdrop').style.display = 'none';
}

async function runMetadataSearch(forceRefresh = false) {
  const q = document.getElementById('metaSearchInput').value.trim();
  const listEl = document.getElementById('metaSearchList');
  const errEl = document.getElementById('metaSearchError');
  errEl.style.display = 'none';
  if (!q) {
    listEl.innerHTML = '<div style="font-size:12px; color:var(--dim); padding:8px;">Enter a title to search.</div>';
    return;
  }
  listEl.innerHTML = '<div style="font-size:12px; color:var(--dim); padding:8px;">Searching IGDB...</div>';
  const res = await fetch('/api/metadata-search', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ gameId: metaModalGameId, query: q, forceRefresh })
  });
  const out = await res.json();
  if (out.metadataStatus) appState.metadataStatus = out.metadataStatus;
  if (!out.ok || out.error) {
    errEl.textContent = out.error || 'No metadata results returned.';
    errEl.style.display = out.error ? 'block' : 'none';
  }
  metaSearchResults = Array.isArray(out.results) ? out.results : [];
  if (!metaSearchResults.length) {
    listEl.innerHTML = '<div style="font-size:12px; color:var(--dim); padding:8px;">No games found on IGDB for this query.</div>';
    document.getElementById('metaPreviewPane').innerHTML = '<div style="font-size:12.5px; color:var(--dim);">Try refining the search title above (e.g., removing edition tags or subtitles).</div>';
    document.getElementById('btnMetaApply').disabled = true;
    return;
  }
  renderMetaSearchList();
  selectMetaSearchResult(0);
}

function renderMetaSearchList() {
  const listEl = document.getElementById('metaSearchList');
  listEl.innerHTML = metaSearchResults.map((item, idx) => {
    const year = item.releaseDate ? item.releaseDate.slice(0, 4) : '';
    const sub = [year, (item.genres || []).slice(0, 2).join(', ')].filter(Boolean).join(' · ');
    return `
      <button class="meta-res-item ${idx === metaSelectedIndex ? 'active' : ''}" onclick="selectMetaSearchResult(${idx})">
        ${item.coverUrl ? `<img class="meta-res-thumb" src="${esc(item.coverUrl)}" />` : '<div class="meta-res-thumb"></div>'}
        <div style="min-width:0; flex:1;">
          <div style="font-size:12.5px; font-weight:600; color:var(--text-strong); white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${esc(item.title)}</div>
          <div style="font-size:11px; color:var(--muted); white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${esc(sub || item.category || 'Game')}</div>
        </div>
      </button>`;
  }).join('');
}

function selectMetaSearchResult(idx) {
  metaSelectedIndex = idx;
  renderMetaSearchList();
  const item = metaSearchResults[idx];
  const pane = document.getElementById('metaPreviewPane');
  const applyBtn = document.getElementById('btnMetaApply');
  if (!item) {
    applyBtn.disabled = true;
    return;
  }
  applyBtn.disabled = false;
  const fields = [];
  if (item.releaseDate) fields.push(['Release Date', item.releaseDate]);
  if (item.developers && item.developers.length) fields.push(['Developer', item.developers.join(', ')]);
  if (item.publishers && item.publishers.length) fields.push(['Publisher', item.publishers.join(', ')]);
  if (item.genres && item.genres.length) fields.push(['Genres', item.genres.join(', ')]);
  if (item.platforms && item.platforms.length) fields.push(['Platforms', item.platforms.slice(0, 6).join(', ')]);
  if (typeof item.rating === 'number') fields.push(['Rating', `${item.rating} / 100`]);
  if (item.franchise) fields.push(['Series / Franchise', item.franchise]);
  if (item.category) fields.push(['Category', item.category]);

  pane.innerHTML = `
    <div class="meta-preview-head">
      ${item.coverUrl ? `<img class="meta-preview-cover" src="${esc(item.coverUrl)}" />` : ''}
      <div style="min-width:0; flex:1;">
        <h4 style="font-size:16px; margin:0 0 4px; color:var(--text-strong);">${esc(item.title)}</h4>
        <div style="font-size:11.5px; color:var(--dim);">IGDB ID #${esc(item.igdbId)}</div>
        ${item.summary ? `<p style="font-size:12px; color:var(--text); line-height:1.45; margin:8px 0 0; max-height:105px; overflow-y:auto;">${esc(item.summary)}</p>` : ''}
      </div>
    </div>
    ${fields.length ? `<div class="meta-kv-grid">${fields.map(([k, v]) => `<div class="meta-kv-item"><div class="meta-kv-lbl">${esc(k)}</div><div class="meta-kv-val">${esc(v)}</div></div>`).join('')}</div>` : ''}
    ${(item.screenshots && item.screenshots.length) ? `<div style="display:flex; gap:6px; overflow-x:auto;">${item.screenshots.slice(0, 4).map(su => `<img src="${esc(su)}" style="height:64px; aspect-ratio:16/9; object-fit:cover; border-radius:4px; border:1px solid var(--border-glass);" />`).join('')}</div>` : ''}
  `;
}

async function applySelectedMetadata() {
  const item = metaSearchResults[metaSelectedIndex];
  if (!metaModalGameId || !item) return;
  const applyArtwork = document.getElementById('chkMetaApplyArt').checked;
  const replaceTitle = document.getElementById('chkMetaReplaceTitle').checked;
  const btn = document.getElementById('btnMetaApply');
  btn.disabled = true;
  btn.textContent = 'Applying...';
  try {
    const res = await fetch('/api/metadata-apply', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        gameId: metaModalGameId,
        igdbId: item.igdbId,
        metadata: item,
        applyArtwork,
        replaceTitle
      })
    });
    const out = await res.json();
    if (out.ok) {
      const targetId = metaModalGameId;
      closeMetadataSearchModal();
      await refresh(true);
      if (selectedGameId === targetId) renderDetailsView();
      showToast(`Applied IGDB metadata for "${item.title}".`, true);
    } else {
      showToast(out.error || 'Failed to apply metadata.');
    }
  } finally {
    btn.disabled = false;
    btn.textContent = 'Apply Metadata';
  }
}

async function refreshGameMetadata(gameId) {
  if (getSettings().offlineMode) {
    showToast('Offline Mode is enabled. Cached metadata remains visible locally.');
    return;
  }
  showToast('Refreshing metadata from IGDB & SteamGridDB...');
  const res = await fetch('/api/metadata-refresh', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ gameId })
  });
  const out = await res.json();
  if (out.ok) {
    await refresh(true);
    if (selectedGameId === gameId) renderDetailsView();
    showToast('Metadata refreshed (custom settings & artwork preserved).', true);
  } else if (out.needsSelection) {
    showToast(out.error || 'Select the matching IGDB entry.');
    openMetadataSearchModal(gameId, out.query || '');
  } else {
    showToast(out.error || 'Could not refresh metadata.');
  }
}

// --- STEAMGRIDDB ARTWORK SELECTION CONTROLLER ---
let artModalGameId = null;
let artModalSgdbId = null;
let artBuckets = { grid: [], vertical_cover: [], hero: [], logo: [], icon: [] };
let activeArtTab = 'grid';
let selectedArtUrl = '';

const ART_TAB_SLOT_MAP = {
  grid: 'logoUrl',
  vertical_cover: 'logoUrl',
  hero: 'bannerUrl',
  logo: 'artLogoUrl',
  icon: 'iconUrl'
};

function openArtworkModal(gameId) {
  artModalGameId = gameId;
  artModalSgdbId = null;
  selectedArtUrl = '';
  activeArtTab = 'grid';
  const g = (appState.data.games || []).find(x => x.id === gameId);
  const query = (g && g.metadata && g.metadata.title) ? g.metadata.title : (g ? g.title : '');
  document.getElementById('artSearchInput').value = query;
  document.getElementById('artModalSub').textContent = g ? `Library target: ${g.title}` : 'Browse SteamGridDB artwork';
  document.getElementById('artModalError').style.display = 'none';
  document.getElementById('artGameMatchSelect').innerHTML = '';
  document.getElementById('artStyleFilter').value = 'all';
  document.getElementById('artOrientFilter').value = 'all';
  document.getElementById('btnArtApply').disabled = true;
  setArtworkTab('grid', false);
  document.getElementById('artworkBackdrop').style.display = 'grid';
  runArtworkSearch(false);
}

function closeArtworkModal() {
  artModalGameId = null;
  document.getElementById('artworkBackdrop').style.display = 'none';
}

function setArtworkTab(tab, redraw = true) {
  activeArtTab = tab;
  selectedArtUrl = '';
  document.getElementById('btnArtApply').disabled = true;
  document.querySelectorAll('.art-tab-btn').forEach(b => {
    b.classList.toggle('active', b.getAttribute('data-art-tab') === tab);
  });
  const slotLabel = {
    grid: 'Library Card Cover',
    vertical_cover: 'Library Cover / Poster',
    hero: 'Details Hero Banner',
    logo: 'Game Logo Asset',
    icon: 'Game Icon / Details Avatar'
  }[tab] || 'Artwork';
  document.getElementById('artSelectionInfo').textContent = `Applies to: ${slotLabel}`;
  if (redraw) renderArtworkGrid();
}

async function runArtworkSearch(forceSearch = false, explicitSgdbId = null) {
  const q = document.getElementById('artSearchInput').value.trim();
  const gridEl = document.getElementById('artGrid');
  const errEl = document.getElementById('artModalError');
  errEl.style.display = 'none';
  gridEl.innerHTML = '<div style="font-size:12px; color:var(--dim); padding:10px;">Loading SteamGridDB artwork...</div>';

  const payload = { gameId: artModalGameId, query: q, forceRefresh: Boolean(forceSearch && !explicitSgdbId) };
  if (explicitSgdbId) payload.sgdbId = Number(explicitSgdbId);

  const res = await fetch('/api/artwork-search', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  });
  const out = await res.json();
  const sel = document.getElementById('artGameMatchSelect');
  const matches = Array.isArray(out.sgdbGames) ? out.sgdbGames : [];
  if (matches.length && !explicitSgdbId) {
    sel.innerHTML = matches.map(m => `<option value="${m.id}">${esc(m.name)}${m.verified ? ' ✓' : ''}</option>`).join('');
    if (out.selectedSgdbId) sel.value = String(out.selectedSgdbId);
  } else if (!matches.length && !explicitSgdbId) {
    sel.innerHTML = '<option value="">No SGDB matches</option>';
  }
  artModalSgdbId = out.selectedSgdbId || explicitSgdbId || null;
  artBuckets = Object.assign({ grid: [], vertical_cover: [], hero: [], logo: [], icon: [] }, out.artwork || {});
  if (out.error) {
    errEl.textContent = out.error;
    errEl.style.display = 'block';
  }
  renderArtworkGrid();
}

function onArtworkGameChange(sgdbId) {
  if (!sgdbId) return;
  runArtworkSearch(true, sgdbId);
}

function renderArtworkGrid() {
  const gridEl = document.getElementById('artGrid');
  const styleFilter = document.getElementById('artStyleFilter').value;
  const orientFilter = document.getElementById('artOrientFilter').value;
  let items = Array.isArray(artBuckets[activeArtTab]) ? artBuckets[activeArtTab] : [];
  if (styleFilter !== 'all') items = items.filter(x => (x.style || '').toLowerCase() === styleFilter);
  if (orientFilter !== 'all') items = items.filter(x => x.orientation === orientFilter);

  if (!items.length) {
    gridEl.innerHTML = '<div style="font-size:12.5px; color:var(--dim); padding:12px;">No artwork found in this category/filter.</div>';
    return;
  }
  const isPortrait = activeArtTab === 'vertical_cover';
  gridEl.innerHTML = items.map(item => {
    const active = selectedArtUrl === item.url;
    const dims = (item.width && item.height) ? `${item.width}x${item.height}` : '';
    return `
      <button class="art-tile ${active ? 'active' : ''}" onclick="selectArtworkItem(decodeURIComponent('${encodeURIComponent(item.url)}'))">
        <img class="art-thumb ${isPortrait ? 'portrait' : ''}" loading="lazy" src="${esc(item.thumb || item.url)}" />
        <div class="art-meta-line">
          <span>${esc(dims || item.style || 'art')}</span>
          <span>${esc(item.author || '')}</span>
        </div>
      </button>`;
  }).join('');
}

function selectArtworkItem(url) {
  selectedArtUrl = url;
  document.getElementById('btnArtApply').disabled = !url;
  renderArtworkGrid();
}

async function applySelectedArtwork() {
  if (!artModalGameId || !selectedArtUrl) return;
  const slot = ART_TAB_SLOT_MAP[activeArtTab] || 'logoUrl';
  const btn = document.getElementById('btnArtApply');
  btn.disabled = true;
  btn.textContent = 'Saving...';
  try {
    const res = await fetch('/api/artwork-apply', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        gameId: artModalGameId,
        slot,
        url: selectedArtUrl,
        sgdbId: artModalSgdbId
      })
    });
    const out = await res.json();
    if (out.ok) {
      const targetId = artModalGameId;
      closeArtworkModal();
      await refresh(true);
      if (selectedGameId === targetId) renderDetailsView();
      showToast('Artwork updated & locked against automatic overwrite.', true);
    } else {
      showToast(out.error || 'Could not apply artwork.');
    }
  } finally {
    btn.disabled = false;
    btn.textContent = 'Apply Artwork';
  }
}

async function browseCustomBg() {
  const res = await fetch('/api/browse-image', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ kind: 'bg' })
  });
  const out = await res.json();
  if (out.ok && out.url) {
    await updateSetting('customBg', out.url);
    showToast('Updated background image!');
  }
}

async function importCustomFont() {
  const res = await fetch('/api/import-font', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({})
  });
  const out = await res.json();
  if (out.ok && out.font) {
    showToast(`Imported font: ${out.font.name}`);
    await refresh(true);
    renderSettingsUI();
  } else if (out.error) {
    showToast(out.error);
  }
}

async function deleteActiveCustomFont() {
  const cur = getSettings().fontFamily || '';
  if (!cur.startsWith('custom:')) return;
  const file = cur.slice(7);
  await fetch('/api/delete-font', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ file })
  });
  showToast('Removed custom font.');
  await refresh(true);
  renderSettingsUI();
}

async function importLibrary(mode) {
  const res = await fetch('/api/import-library', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ mode })
  });
  const out = await res.json();
  if (out.ok) {
    showToast(`Restored library (${out.totalGames} games total)!`);
    await refresh();
  } else if (out.error && out.error !== 'No file selected') {
    showToast(`Import failed: ${out.error}`);
  }
}

// Quick Launch Pin & Reorder
async function pinQuickLaunch(gameId, mode = 'toggle') {
  const res = await fetch('/api/quick-launch-pin', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ gameId, mode })
  });
  const out = await res.json();
  if (out.ok) {
    showToast(out.pinned ? 'Pinned to Quick Launch' : 'Removed from Quick Launch');
    await refresh();
  }
}

async function reorderQuickLaunch(gameId, direction) {
  await fetch('/api/quick-launch-reorder', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ gameId, direction })
  });
  await refresh();
}

function qlDragStart(evt, gameId) {
  draggedQlId = gameId;
  evt.dataTransfer.effectAllowed = 'move';
  const row = evt.currentTarget;
  if (row) row.classList.add('dragging');
}

function qlDragOver(evt) {
  evt.preventDefault();
  evt.dataTransfer.dropEffect = 'move';
}

async function qlDrop(evt, targetId) {
  evt.preventDefault();
  if (!draggedQlId || draggedQlId === targetId) return;
  const order = [...(appState.data.quickLaunch || [])];
  const fromIdx = order.indexOf(draggedQlId);
  const toIdx = order.indexOf(targetId);
  if (fromIdx < 0 || toIdx < 0) return;
  order.splice(fromIdx, 1);
  order.splice(toIdx, 0, draggedQlId);
  draggedQlId = null;
  await fetch('/api/quick-launch-reorder', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ order })
  });
  await refresh();
}

function qlDragEnd(evt) {
  draggedQlId = null;
  if (evt.currentTarget) evt.currentTarget.classList.remove('dragging');
}

// Card Single-Click vs Double-Click & Bulk Selection & Random Picker
function handleCardClick(evt, gameId) {
  if (selectModeActive || evt.ctrlKey || evt.metaKey || selectedIds.size > 0) {
    evt.stopPropagation();
    if (selectedIds.has(gameId)) selectedIds.delete(gameId);
    else selectedIds.add(gameId);
    renderFromCache();
    return;
  }
  clearTimeout(cardClickTimer);
  cardClickTimer = setTimeout(() => {
    openGameDetails(gameId);
  }, 210);
}

function handleCardDblClick(evt, gameId) {
  evt.stopPropagation();
  clearTimeout(cardClickTimer);
  const g = (appState.data.games || []).find(x => x.id === gameId);
  if (!g) return;
  if (g.launchPath && !g.exeMissing) launchGame(gameId);
  else locateGame(gameId);
}

function toggleSelectMode() {
  selectModeActive = !selectModeActive;
  if (!selectModeActive) selectedIds.clear();
  renderFromCache();
  showToast(selectModeActive ? 'Multi-select active: click games to select' : 'Multi-select off');
}

function pickRandomGame() {
  const games = (appState.data.games || []).filter(g => lastFilteredIds.includes(g.id));
  if (!games.length) {
    showToast('No games in current view to pick from.');
    return;
  }
  const playable = games.filter(g => g.launchPath && !g.exeMissing);
  const pool = playable.length ? playable : games;
  const picked = pool[Math.floor(Math.random() * pool.length)];
  openGameDetails(picked.id);
  showToast(`Random pick: ${picked.title}!`);
}

function filterToBroken() {
  closeTimeline();
  if (selectedGameId) closeGameDetails();
  document.getElementById('statusFilter').value = 'missing';
  selectedCollection = 'ALL';
  renderFromCache();
}

function updateBulkBar() {
  const bar = document.getElementById('bulkBar');
  const validIds = new Set((appState.data.games || []).map(g => g.id));
  [...selectedIds].forEach(id => { if (!validIds.has(id)) selectedIds.delete(id); });
  if (selectedIds.size > 0) {
    bar.classList.add('open');
    document.getElementById('bulkCount').textContent = `${selectedIds.size} selected`;
  } else {
    bar.classList.remove('open');
  }
}

function clearSelection() {
  selectModeActive = false;
  if (selectedIds.size === 0) {
    renderFromCache();
    return;
  }
  selectedIds.clear();
  renderFromCache();
}

async function bulkAction(action, category = '', extra = {}) {
  const gameIds = [...selectedIds];
  if (!gameIds.length) return;
  const res = await fetch('/api/bulk-action', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(Object.assign({ action, gameIds, category }, extra))
  });
  const out = await res.json();
  if (out.ok) {
    if (action === 'remove') selectedIds.clear();
    await refresh(true);
    const lbl = action === 'pin' ? `Pinned ${out.count} game(s) to Quick Launch`
      : action === 'remove' ? `Removed ${out.count} game(s)`
      : action === 'move-category' ? `Moved ${out.count} game(s) to "${category}"`
      : `Updated ${out.count} game(s)`;
    showToast(lbl, true);
  }
}

function bulkAddCategory() {
  const cat = prompt('Category name to add to selected games:');
  if (!cat || !cat.trim()) return;
  bulkAction('add-category', cat.trim());
}

function bulkMoveCategory() {
  const cat = prompt('Move selected games to category (replaces existing categories):');
  if (!cat || !cat.trim()) return;
  bulkAction('move-category', cat.trim());
}

function bulkEditProps() {
  const genre = prompt('New Genre for selected games (leave blank to keep existing):');
  if (genre === null) return;
  const args = prompt('New Launch Arguments for selected games (leave blank to skip):');
  const payload = {};
  if (genre.trim()) payload.genre = genre.trim();
  if (args !== null && args.trim()) payload.launchArgs = args.trim();
  if (!Object.keys(payload).length) return;
  bulkAction('bulk-edit', '', payload);
}

// Undo & Duplicate Detection & Gaming Timeline
async function undoLastAction() {
  const res = await fetch('/api/undo', { method: 'POST' });
  const out = await res.json();
  if (out.ok) {
    await refresh(true);
    if (selectedGameId) renderDetailsView();
    showToast(`Undid: ${out.label}`);
  } else {
    showToast(out.error || 'Nothing to undo');
  }
}

async function findDuplicatesModal() {
  const res = await fetch('/api/find-duplicates', { method: 'POST' });
  const out = await res.json();
  const listEl = document.getElementById('dupList');
  if (!out.groups || out.groups.length === 0) {
    listEl.innerHTML = '<p style="font-size:13px; color:var(--green);">No duplicate games detected in your library!</p>';
  } else {
    listEl.innerHTML = out.groups.map(grp => {
      const sorted = [...grp].sort((a, b) => (b.totalSeconds || 0) - (a.totalSeconds || 0));
      const keep = sorted[0];
      const allIds = sorted.map(x => x.id);
      const rows = sorted.map((g, idx) => `
        <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; font-size:12px;">
          <span style="min-width:0; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">${idx === 0 ? '&#9733; ' : ''}${esc(g.title)} <span style="color:var(--dim);">(${esc(g.exeName || 'no exe')})</span></span>
          <span style="color:var(--accent); flex-shrink:0;">${fmtHumanDur(g.totalSeconds || 0)}</span>
        </div>`).join('');
      return `
        <div class="scan-item">
          <div style="display:flex; justify-content:space-between; align-items:center;">
            <strong style="font-size:13px;">${esc(keep.title)} (${grp.length} entries)</strong>
            <button class="btn primary" style="padding:4px 10px; font-size:11.5px;" onclick='mergeDuplicateGroup(${JSON.stringify(keep.id)}, ${JSON.stringify(allIds)})'>Merge Into Top</button>
          </div>
          ${rows}
        </div>`;
    }).join('');
  }
  document.getElementById('dupBackdrop').style.display = 'grid';
}

async function mergeDuplicateGroup(keepId, allIds) {
  const res = await fetch('/api/merge-duplicates', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ keepId, mergeIds: allIds })
  });
  const out = await res.json();
  if (out.ok) {
    await refresh(true);
    findDuplicatesModal();
    showToast('Merged duplicate entries!', true);
  }
}

let timelineSubTab = 'activity';

function openTimeline(range = timelineRange, subTab = timelineSubTab) {
  timelineRange = range || '7d';
  timelineSubTab = subTab || 'activity';
  lastMainView = 'timeline';
  selectedGameId = null;
  hideAllMainViews();
  document.getElementById('timelineView').classList.add('open');
  renderFromCache();
  renderTimelineView();
}

function setTimelineSubTab(tab) {
  timelineSubTab = tab;
  renderTimelineView();
}

function closeTimeline() {
  document.getElementById('timelineView').classList.remove('open');
  openHome();
}

function setTimelineRange(r) {
  timelineRange = r;
  renderTimelineView();
}

function renderTimelineView() {
  const tv = document.getElementById('timelineView');
  if (!tv) return;
  const games = appState.data.games || [];
  const sessions = appState.data.sessions || [];
  const gameMap = {};
  games.forEach(g => { gameMap[g.id] = g; });

  const nowMs = Date.now();
  const cutoffMs = timelineRange === '7d' ? nowMs - 7 * 86400000
    : timelineRange === '30d' ? nowMs - 30 * 86400000
    : timelineRange === '365d' ? nowMs - 365 * 86400000
    : 0;

  const filteredSess = sessions.filter(s => {
    const t = new Date(s.startTime).getTime() || 0;
    return t >= cutoffMs;
  });

  const perGame = {};
  const activeDaySet = new Set();
  const grouped = {};
  let totalSec = 0;

  filteredSess.forEach(s => {
    const sec = Number(s.durationSeconds || 0);
    totalSec += sec;
    const gid = s.gameId || 'unknown';
    if (!perGame[gid]) perGame[gid] = { id: gid, title: (gameMap[gid] && gameMap[gid].title) || 'Unknown Game', seconds: 0, count: 0 };
    perGame[gid].seconds += sec;
    perGame[gid].count += 1;

    const dt = new Date(s.startTime);
    const dayKey = isNaN(dt.getTime()) ? 'Unknown Date'
      : (timelineRange === '365d' || timelineRange === 'all'
        ? dt.toLocaleDateString(undefined, { month: 'long', year: 'numeric' })
        : dt.toLocaleDateString(undefined, { weekday: 'short', month: 'short', day: 'numeric' }));
    if (!isNaN(dt.getTime())) activeDaySet.add(dt.toDateString());
    if (!grouped[dayKey]) grouped[dayKey] = [];
    grouped[dayKey].push(s);
  });

  const rankedGames = Object.values(perGame).sort((a, b) => b.seconds - a.seconds);
  const maxGameSec = rankedGames.length ? Math.max(rankedGames[0].seconds, 1) : 1;
  const topTitle = rankedGames.length ? rankedGames[0].title : '—';

  const tabBtn = (k, label) => `<button class="note-tab-btn ${timelineRange === k ? 'active' : ''}" onclick="setTimelineRange('${k}')">${label}</button>`;

  const gameBreakdownHtml = rankedGames.length ? rankedGames.map(rg => `
    <div class="tl-game-row" onclick="${gameMap[rg.id] ? `openGameDetails('${rg.id}')` : ''}">
      <div style="display:flex; justify-content:space-between; align-items:center; gap:8px;">
        <strong style="font-size:13px; color:var(--text-strong); overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">${esc(rg.title)}</strong>
        <span style="font-size:12px; font-weight:700; color:var(--accent); flex-shrink:0;">${fmtHumanDur(rg.seconds)} (${rg.count})</span>
      </div>
      <div class="tl-track"><div class="tl-fill" style="width:${Math.max(5, Math.round((rg.seconds / maxGameSec) * 100))}%"></div></div>
    </div>`).join('') : '<span style="font-size:12.5px; color:var(--dim);">No play sessions logged in this period yet.</span>';

  const groupKeys = Object.keys(grouped);
  const logHtml = groupKeys.length ? groupKeys.map(dk => `
    <div style="display:flex; flex-direction:column; gap:6px; margin-bottom:10px;">
      <div style="font-size:11px; font-weight:700; color:var(--dim); text-transform:uppercase; letter-spacing:0.04em;">${esc(dk)}</div>
      ${grouped[dk].map(sess => {
        const g = gameMap[sess.gameId];
        const tStr = new Date(sess.startTime).toLocaleTimeString(undefined, { hour: '2-digit', minute: '2-digit' });
        return `
          <div class="session-row" onclick="${g ? `openGameDetails('${g.id}')` : ''}">
            <div style="min-width:0;">
              <div style="font-weight:600; color:var(--text-strong); white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${esc(g ? g.title : 'Unknown Game')}</div>
              <div style="font-size:11px; color:var(--dim);">${tStr}</div>
            </div>
            <div class="session-badge">+${fmtHMS(sess.durationSeconds)}</div>
          </div>`;
      }).join('')}
    </div>`).join('') : '<span style="font-size:12.5px; color:var(--dim);">Sessions in this timeframe will appear chronologically here.</span>';

  tv.innerHTML = `
    <div class="details-topbar">
      <button class="btn ghost-sm" onclick="closeTimeline()">&larr; Back to Library</button>
      <div style="display:flex; align-items:center; gap:10px; flex-wrap:wrap;">
        <h2 style="font-size:16px; color:var(--text-strong); margin:0;">Gaming Timeline</h2>
        <div class="subview-tabs">
          <button class="subview-tab ${timelineSubTab === 'activity' ? 'active' : ''}" onclick="setTimelineSubTab('activity')">Session Activity</button>
          <button class="subview-tab ${timelineSubTab === 'history' ? 'active' : ''}" onclick="setTimelineSubTab('history')">Game History (${(appState.data.history || []).length})</button>
        </div>
      </div>
      <div class="timeline-tabs">
        ${tabBtn('7d', 'Past 7 Days')}
        ${tabBtn('30d', 'Past 30 Days')}
        ${tabBtn('365d', 'Past Months')}
        ${tabBtn('all', 'All Time')}
      </div>
    </div>
    ${timelineSubTab === 'history' ? renderHistoryTabHtml(gameMap) : `
    <section class="details-stats-bar">
      <div class="d-stat-box"><div class="d-stat-lbl">Time in Period</div><div class="d-stat-val">${fmtHumanDur(totalSec)}</div></div>
      <div class="d-stat-box"><div class="d-stat-lbl">Games Played</div><div class="d-stat-val">${rankedGames.length}</div></div>
      <div class="d-stat-box"><div class="d-stat-lbl">Active Days</div><div class="d-stat-val">${activeDaySet.size}</div></div>
      <div class="d-stat-box"><div class="d-stat-lbl">Top Game</div><div class="d-stat-val" style="font-size:14px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;" title="${esc(topTitle)}">${esc(topTitle)}</div></div>
    </section>

    <div class="tl-cols">
      <div class="details-panel">
        <h4><span>Total Time Played Per Game</span><span style="font-size:11px; color:var(--dim);">${rankedGames.length} game(s)</span></h4>
        <div style="display:flex; flex-direction:column; gap:8px; max-height:430px; overflow-y:auto;">${gameBreakdownHtml}</div>
      </div>
      <div class="details-panel">
        <h4><span>Activity Timeline</span><span style="font-size:11px; color:var(--dim);">${filteredSess.length} session(s)</span></h4>
        <div style="max-height:430px; overflow-y:auto; padding-right:2px;">${logHtml}</div>
      </div>
    </div>`}
  `;
}

// ==========================================
// DEDICATED HOME LANDING PAGE
// ==========================================
let homeRandomFilter = 'all';
let homeRandomGameId = '';
let homePickerMode = 'playNext';
let homeEditOrder = [];

const HOME_SECTION_LABELS = {
  library_random: 'Library Summary & Random Game',
  continue_playing: 'Continue Playing',
  play_next: 'Play Next Queue',
  gaming_activity: 'Gaming Activity (This Week)'
};

function getHomePrefsClean() {
  const s = getSettings();
  const raw = (s && s.homePrefs) || {};
  const valid = ['library_random', 'continue_playing', 'play_next', 'gaming_activity'];
  const order = Array.isArray(raw.sectionOrder) ? raw.sectionOrder.filter(x => valid.includes(x)) : [];
  valid.forEach(x => { if (!order.includes(x)) order.push(x); });
  const hidden = Array.isArray(raw.hiddenSections) ? raw.hiddenSections : [];
  const lim = raw.limits || {};
  return {
    featuredGameId: raw.featuredGameId || '',
    hiddenSections: hidden,
    sectionOrder: order,
    limits: {
      quickLaunch: Math.max(2, Math.min(10, Number(lim.quickLaunch || 6))),
      continuePlaying: Math.max(2, Math.min(8, Number(lim.continuePlaying || 4))),
      playNext: Math.max(2, Math.min(10, Number(lim.playNext || 5)))
    }
  };
}

function detectGameLauncher(g) {
  const lp = String((g && g.launchPath) || '').toLowerCase();
  if (lp.startsWith('steam://') || lp.includes('\\steamapps\\') || lp.includes('/steamapps/')) {
    return { key: 'steam', label: 'Steam', color: '#3b82f6' };
  }
  if (lp.startsWith('com.epicgames.launcher://') || lp.includes('\\epic games\\')) {
    return { key: 'epic', label: 'Epic Games', color: '#94a3b8' };
  }
  if (lp.includes('\\gog games\\') || lp.includes('gog galaxy')) {
    return { key: 'gog', label: 'GOG', color: '#a855f7' };
  }
  if (lp.includes('\\xboxgames\\') || lp.startsWith('ms-windows-store://') || lp.includes('windowsapps')) {
    return { key: 'xbox', label: 'Xbox', color: '#22c55e' };
  }
  if (lp.includes('ubisoft')) {
    return { key: 'ubisoft', label: 'Ubisoft', color: '#06b6d4' };
  }
  return { key: 'standalone', label: 'PC / Standalone', color: '#f59e0b' };
}

let _enrichedCache = { key: '', list: [] };

function getEnrichedLibraryGames() {
  const { data, live } = appState;
  const activeId = live && live.activeGame ? live.activeGame.id : '';
  const extraSec = live && live.activeGame ? Math.floor(live.currentSessionSeconds || 0) : 0;
  const key = `${appState.rev || 0}|${(data.games || []).length}|${(data.sessions || []).length}|${activeId}|${Math.floor(extraSec / 5)}`;
  if (_enrichedCache.key === key && _enrichedCache.list.length) return _enrichedCache.list;

  const sessions = data.sessions || [];
  const latestTs = {};
  const counts = {};
  sessions.forEach(sess => {
    counts[sess.gameId] = (counts[sess.gameId] || 0) + 1;
    const t = new Date(sess.endTime || sess.startTime).getTime() || 0;
    if (t > (latestTs[sess.gameId] || 0)) latestTs[sess.gameId] = t;
  });
  const list = (data.games || []).map(g => {
    const isRunning = activeId === g.id;
    const extra = isRunning ? extraSec : 0;
    const storedTs = g.lastPlayed ? (new Date(g.lastPlayed).getTime() || 0) : 0;
    const lastTs = isRunning ? Date.now() : Math.max(latestTs[g.id] || 0, storedTs);
    return {
      ...g,
      isRunning,
      liveTotal: (g.totalSeconds || 0) + extra,
      sessCount: counts[g.id] || 0,
      lastPlayedTs: lastTs,
      lastPlayedIso: lastTs ? new Date(lastTs).toISOString() : '',
      launcher: detectGameLauncher(g)
    };
  });
  _enrichedCache = { key, list };
  return list;
}

function getFilteredRandomPool(allGames, filterMode) {
  if (filterMode === 'installed') return allGames.filter(g => g.launchPath && !g.exeMissing);
  if (filterMode === 'favorites') return allGames.filter(g => (g.collections || []).includes('Favorites'));
  if (filterMode === 'backlog') {
    const pnSet = new Set(appState.data.playNext || []);
    return allGames.filter(g => pnSet.has(g.id) || (g.collections || []).some(c => c.toLowerCase() === 'backlog' || c.toLowerCase() === 'want to play'));
  }
  if (filterMode !== 'all') return allGames.filter(g => (g.collections || []).includes(filterMode));
  return allGames;
}

function rerollHomeGame(redraw = true) {
  const pool = getFilteredRandomPool(getEnrichedLibraryGames(), homeRandomFilter);
  if (!pool.length) {
    homeRandomGameId = '';
  } else if (pool.length === 1) {
    homeRandomGameId = pool[0].id;
  } else {
    const choices = pool.filter(g => g.id !== homeRandomGameId);
    const pick = choices[Math.floor(Math.random() * choices.length)] || pool[0];
    homeRandomGameId = pick.id;
  }
  if (redraw) renderHomeView();
}

async function togglePlayNext(gameId, mode = 'toggle') {
  const res = await fetch('/api/play-next', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ gameId, mode })
  });
  const out = await res.json();
  if (out.ok) {
    await refresh(true);
    showToast(out.queued ? 'Added to Play Next queue' : 'Removed from Play Next queue', true);
  }
}

async function reorderPlayNext(gameId, direction) {
  const res = await fetch('/api/play-next', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ gameId, mode: 'reorder', direction })
  });
  const out = await res.json();
  if (out.ok) await refresh(true);
}

async function setHomeFeaturedGame(gameId) {
  const hp = getHomePrefsClean();
  hp.featuredGameId = gameId || '';
  await updateSetting('homePrefs', hp);
  showToast(gameId ? 'Updated Home featured game!' : 'Featured game set to automatic.');
  if (document.getElementById('homeView').classList.contains('open')) renderHomeView();
}

function renderHomeView() {
  const hv = document.getElementById('homeView');
  if (!hv) return;
  const allGames = getEnrichedLibraryGames();
  const byId = {};
  allGames.forEach(g => { byId[g.id] = g; });
  const hp = getHomePrefsClean();
  const hidden = new Set(hp.hiddenSections || []);
  const m = getCachedStatsModel();

  // Compute current week summary from real validated sessions
  const now = new Date();
  const dow = (now.getDay() + 6) % 7;
  const weekStart = new Date(now.getFullYear(), now.getMonth(), now.getDate() - dow, 0, 0, 0, 0);
  const weekStartMs = weekStart.getTime();
  const weekSess = m.cleanSess.filter(s => s.startMs >= weekStartMs);
  const weekSec = weekSess.reduce((a, s) => a + s.durationSeconds, 0);
  const weekByGame = {};
  const weekDaysSec = [0, 0, 0, 0, 0, 0, 0];
  weekSess.forEach(s => {
    weekByGame[s.gameId] = (weekByGame[s.gameId] || 0) + s.durationSeconds;
    const d = new Date(s.startTime);
    if (!isNaN(d.getTime())) weekDaysSec[(d.getDay() + 6) % 7] += s.durationSeconds;
  });
  const topWeekPair = Object.entries(weekByGame).sort((a, b) => b[1] - a[1])[0] || null;
  const topWeekGame = topWeekPair ? byId[topWeekPair[0]] : null;

  const subMsg = appState.live && appState.live.activeGame
    ? `Playing ${appState.live.activeGame.title} · ${fmtHumanDur(weekSec)} this week`
    : (allGames.length ? `${allGames.length} game(s) in library · ${fmtHumanDur(weekSec)} logged this week` : 'Personal PC launcher & playtime tracker');

  // 1. Featured Game Hero Selection
  let featured = null;
  let kicker = 'FEATURED PICK';
  if (appState.live && appState.live.activeGame && byId[appState.live.activeGame.id]) {
    featured = byId[appState.live.activeGame.id];
    kicker = 'CURRENTLY RUNNING';
  } else if (hp.featuredGameId && byId[hp.featuredGameId]) {
    featured = byId[hp.featuredGameId];
    kicker = 'PINNED FEATURED';
  } else {
    const played = [...allGames].filter(g => g.lastPlayedTs > 0).sort((a, b) => b.lastPlayedTs - a.lastPlayedTs);
    if (played.length) {
      featured = played[0];
      kicker = 'CONTINUE PLAYING';
    } else if (allGames.length) {
      featured = allGames[0];
      kicker = 'READY TO PLAY';
    }
  }

  // Quick Launch Selection (for Hero Right)
  const pinnedQl = (appState.data.quickLaunch || []).map(id => byId[id]).filter(Boolean);
  let qlList = pinnedQl;
  let qlSub = 'Quick Launch';
  if (!qlList.length && allGames.length) {
    const favs = allGames.filter(g => (g.collections || []).includes('Favorites'));
    if (favs.length) {
      qlList = favs;
      qlSub = 'Favorites';
    } else {
      qlList = [...allGames].sort((a, b) => (b.lastPlayedTs - a.lastPlayedTs) || (b.liveTotal - a.liveTotal));
      qlSub = 'Quick Picks';
    }
  }
  qlList = qlList.slice(0, hp.limits.quickLaunch);

  let heroHtml = '';
  if (!allGames.length) {
    heroHtml = `
      <section class="home-hero" style="min-height:190px; align-items:center;">
        <div class="home-hero-inner" style="align-items:center;">
          <div class="home-hero-left">
            <span class="home-kicker">CHRONOPLAY HOME</span>
            <h1 class="home-hero-title" style="color:var(--text-strong);">Your personal gaming space is empty</h1>
            <div style="font-size:13px; color:var(--muted); max-width:520px; line-height:1.45;">
              Add a game executable or scan your Steam, Epic, GOG, Xbox, and local folders to start tracking sessions, building your Play Next queue, and viewing Statistics.
            </div>
            <div class="home-hero-actions">
              <button class="btn primary" onclick="openModal()">+ Add Game</button>
              <button class="btn" onclick="runAutoScan()">Scan for Games</button>
              <button class="btn ghost-sm" onclick="openLibrary()">Open Library</button>
            </div>
          </div>
        </div>
      </section>`;
  } else if (featured) {
    const meta = featured.metadata || {};
    const heroArt = featured.bannerUrl || (meta.screenshots && meta.screenshots[0]) || featured.logoUrl || '';
    const artLogo = meta.artLogoUrl || '';
    const isFav = (featured.collections || []).includes('Favorites');
    const isPn = (appState.data.playNext || []).includes(featured.id);
    const st = getCardStatus(featured);
    const playBtnHtml = featured.isRunning
      ? `<button class="btn play running">Running (${fmtHMS(appState.live.currentSessionSeconds)})</button>`
      : (featured.exeMissing
        ? `<button class="btn warn-btn" onclick="locateGame('${featured.id}')">Locate .EXE</button>`
        : (featured.launchPath
          ? `<button class="btn play" onclick="launchGame('${featured.id}')">&#9654; Play</button>`
          : `<button class="btn primary" onclick="locateGame('${featured.id}')">Set .EXE</button>`));

    const qlHtml = (!hidden.has('quick_launch') && qlList.length) ? `
      <div class="home-hero-right">
        <div style="display:flex; align-items:center; gap:8px; font-size:11px; color:#cbd5e1;">
          <span style="text-transform:uppercase; letter-spacing:0.06em; font-weight:600;">${esc(qlSub)}</span>
          <button class="btn ghost-sm" style="padding:2px 7px; font-size:10.5px; color:#e2e8f0; border-color:rgba(255,255,255,0.22);" onclick="openHomePickerModal('quickLaunch')">Select</button>
        </div>
        <div class="home-ql-strip">
          ${qlList.map(qg => {
            const img = qg.logoUrl || qg.iconUrl;
            const canLaunch = qg.launchPath && !qg.exeMissing;
            return `
              <div class="home-ql-tile ${img ? '' : 'no-img'}" title="${esc(qg.title)} (${canLaunch ? 'Click to Play' : 'Click for Details'})" onclick="${canLaunch ? `launchGame('${qg.id}')` : `openGameDetails('${qg.id}')`}">
                ${img ? `<img src="${esc(img)}" />` : ''}
                <span>${img ? '&#9654;' : esc(qg.title.slice(0, 8))}</span>
              </div>`;
          }).join('')}
        </div>
      </div>` : '';

    heroHtml = `
      <section class="home-hero">
        ${heroArt ? `<img class="home-hero-bg" src="${esc(heroArt)}" />` : ''}
        <div class="home-hero-scrim"></div>
        <div class="home-hero-inner">
          <div class="home-hero-left">
            <span class="home-kicker">${kicker}</span>
            ${artLogo ? `<img class="home-hero-logo" src="${esc(artLogo)}" alt="${esc(featured.title)}" />` : ''}
            <h1 class="home-hero-title" style="${artLogo ? 'font-size:18px;' : ''}">${esc(featured.title)}</h1>
            <div class="home-hero-meta">
              <span class="status-badge ${st.cls}"><span class="s-dot"></span>${st.label}</span>
              <span>${esc(featured.launcher.label)}</span>
              ${featured.liveTotal > 0 ? `<span>&bull; ${fmtHumanDur(featured.liveTotal)} played</span>` : '<span>&bull; Unplayed</span>'}
              ${featured.lastPlayedTs ? `<span>&bull; Last played ${fmtLastPlayed(featured.lastPlayedIso, featured.isRunning)}</span>` : ''}
            </div>
            <div class="home-hero-actions">
              ${playBtnHtml}
              <button class="btn btn-glass-dark" onclick="openGameDetails('${featured.id}')">Quick View</button>
              <button class="btn btn-glass-dark" onclick="toggleFavorite('${featured.id}', event)" title="Toggle Favorite">${isFav ? '&#9733; Favorited' : '&#9734; Favorite'}</button>
              <button class="btn btn-glass-dark" onclick="togglePlayNext('${featured.id}', 'toggle')" title="Toggle in Play Next queue">${isPn ? '&#10003; In Play Next' : '+ Play Next'}</button>
              <button class="btn btn-glass-dark" onclick="openHomePickerModal('featured')" title="Change Featured Game">Change Featured</button>
            </div>
          </div>
          ${qlHtml}
        </div>
      </section>`;
  }

  // Build individual Home sections
  const renderSection = (secKey) => {
    if (hidden.has(secKey)) return '';

    if (secKey === 'library_random') {
      // Launcher breakdown
      const installedCnt = allGames.filter(g => g.launchPath && !g.exeMissing).length;
      const launcherBuckets = {};
      allGames.forEach(g => {
        const l = g.launcher;
        if (!launcherBuckets[l.key]) launcherBuckets[l.key] = { ...l, count: 0 };
        launcherBuckets[l.key].count += 1;
      });
      const launchers = Object.values(launcherBuckets).sort((a, b) => b.count - a.count);
      const distBar = allGames.length
        ? launchers.map(l => `<div style="width:${Math.max(3, Math.round((l.count / allGames.length) * 100))}%; background:${l.color};" title="${esc(l.label)}: ${l.count}"></div>`).join('')
        : '';
      const legendHtml = launchers.length
        ? launchers.map(l => `<span><i class="home-l-dot" style="background:${l.color};"></i>${esc(l.label)} <strong>${l.count}</strong></span>`).join('')
        : '<span>No games indexed yet</span>';

      // Random picker pool
      const pool = getFilteredRandomPool(allGames, homeRandomFilter);
      if (pool.length && (!homeRandomGameId || !pool.some(x => x.id === homeRandomGameId))) {
        homeRandomGameId = pool[0].id;
      } else if (!pool.length) {
        homeRandomGameId = '';
      }
      const rPick = homeRandomGameId ? byId[homeRandomGameId] : null;
      const cols = appState.data.collections || [];
      const customCols = cols.filter(c => c !== 'Favorites' && c !== 'Backlog');

      return `
        <div class="home-split-2">
          <div class="home-panel">
            <div class="home-panel-head">
              <span class="home-panel-title">Your Library</span>
              <button class="btn ghost-sm" style="padding:3px 9px; font-size:11.5px;" onclick="openLibrary()">Browse Library &rarr;</button>
            </div>
            <div style="display:flex; align-items:baseline; gap:10px; flex-wrap:wrap;">
              <strong style="font-size:24px; color:var(--text-strong);">${allGames.length}</strong>
              <span style="font-size:12.5px; color:var(--muted);">game${allGames.length === 1 ? '' : 's'} across ${launchers.length || 0} source${launchers.length === 1 ? '' : 's'} &middot; ${installedCnt} installed</span>
            </div>
            <div class="home-dist-bar">${distBar}</div>
            <div class="home-launcher-legend">${legendHtml}</div>
          </div>

          <div class="home-panel">
            <div class="home-panel-head">
              <span class="home-panel-title">What Should I Play?</span>
              <select class="range-date-inp" onchange="homeRandomFilter=this.value; rerollHomeGame(true);">
                <option value="all" ${homeRandomFilter==='all'?'selected':''}>All Games</option>
                <option value="installed" ${homeRandomFilter==='installed'?'selected':''}>Installed Only</option>
                <option value="favorites" ${homeRandomFilter==='favorites'?'selected':''}>Favorites</option>
                <option value="backlog" ${homeRandomFilter==='backlog'?'selected':''}>Backlog / Play Next</option>
                ${customCols.map(c => `<option value="${esc(c)}" ${homeRandomFilter===c?'selected':''}>${esc(c)}</option>`).join('')}
              </select>
            </div>
            ${rPick ? `
              <div class="home-reroll-card">
                ${(rPick.iconUrl || rPick.logoUrl)
                  ? `<img class="home-reroll-art" src="${esc(rPick.iconUrl || rPick.logoUrl)}" />`
                  : `<div class="home-reroll-art" style="display:grid;place-items:center;font-weight:700;color:var(--accent);">${esc(rPick.title.slice(0,2).toUpperCase())}</div>`}
                <div style="flex:1; min-width:0;">
                  <div style="font-size:14px; font-weight:700; color:var(--text-strong); white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${esc(rPick.title)}</div>
                  <div style="font-size:11.5px; color:var(--muted); margin-top:2px;">${esc(rPick.launcher.label)} &middot; ${rPick.liveTotal > 0 ? fmtHumanDur(rPick.liveTotal) : 'Unplayed'}</div>
                  <div style="display:flex; gap:6px; margin-top:8px; flex-wrap:wrap;">
                    ${rPick.launchPath && !rPick.exeMissing ? `<button class="btn play" style="padding:4px 12px; font-size:11.5px;" onclick="launchGame('${rPick.id}')">&#9654; Play</button>` : `<button class="btn ghost-sm" onclick="openGameDetails('${rPick.id}')">Configure</button>`}
                    <button class="btn ghost-sm" onclick="openGameDetails('${rPick.id}')">Details</button>
                    <button class="btn ghost-sm" onclick="rerollHomeGame(true)">Reroll</button>
                  </div>
                </div>
              </div>
            ` : `<div style="font-size:12px; color:var(--dim); padding:8px 0;">No games match "${esc(homeRandomFilter)}". Try All Games or add games to your library.</div>`}
          </div>
        </div>`;
    }

    if (secKey === 'continue_playing') {
      const recent = [...allGames]
        .filter(g => g.lastPlayedTs > 0 || g.liveTotal > 0)
        .sort((a, b) => (b.lastPlayedTs - a.lastPlayedTs) || (b.liveTotal - a.liveTotal))
        .slice(0, hp.limits.continuePlaying);

      return `
        <div class="home-panel">
          <div class="home-panel-head">
            <span class="home-panel-title">Continue Playing</span>
            <button class="btn ghost-sm" style="padding:3px 9px; font-size:11.5px;" onclick="setSort('recent'); openLibrary();">See More in Library &rarr;</button>
          </div>
          ${recent.length ? `
            <div class="home-continue-grid">
              ${recent.map(g => {
                const img = g.logoUrl || g.iconUrl;
                const st = getCardStatus(g);
                return `
                  <div class="home-cont-card" onclick="openGameDetails('${g.id}')">
                    ${img ? `<img class="home-cont-art" src="${esc(img)}" />` : `<div class="home-cont-art" style="display:grid;place-items:center;font-weight:700;font-size:12px;color:var(--accent);">${esc(g.title.slice(0,2).toUpperCase())}</div>`}
                    <div style="flex:1; min-width:0;">
                      <div style="font-size:13px; font-weight:600; color:var(--text-strong); white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${esc(g.title)}</div>
                      <div style="font-size:11px; color:var(--muted); margin-top:2px;">${fmtLastPlayed(g.lastPlayedIso, g.isRunning)} &middot; ${fmtHumanDur(g.liveTotal)}</div>
                      <div style="margin-top:4px;"><span class="status-badge ${st.cls}" style="font-size:10px; padding:1px 6px;">${st.label}</span></div>
                    </div>
                    <div onclick="event.stopPropagation()">${renderCardActionBtn(g, true)}</div>
                  </div>`;
              }).join('')}
            </div>
          ` : '<div style="font-size:12.5px; color:var(--dim);">No recently played games yet. Launch a game to track playtime and see it here.</div>'}
        </div>`;
    }

    if (secKey === 'play_next') {
      const explicitIds = (appState.data.playNext || []).filter(id => byId[id]);
      const explicitGames = explicitIds.map(id => ({ game: byId[id], queued: true }));
      const explicitSet = new Set(explicitIds);
      const backlogGames = allGames
        .filter(g => !explicitSet.has(g.id) && (g.collections || []).some(c => c.toLowerCase() === 'backlog' || c.toLowerCase() === 'want to play'))
        .map(g => ({ game: g, queued: false }));
      const combined = [...explicitGames, ...backlogGames].slice(0, hp.limits.playNext);

      return `
        <div class="home-split-2" style="grid-template-columns: 1.25fr 1fr;">
          <div class="home-panel">
            <div class="home-panel-head">
              <span class="home-panel-title">Play Next Queue</span>
              <button class="btn ghost-sm" style="padding:3px 9px; font-size:11.5px;" onclick="openHomePickerModal('playNext')">+ Add from Library</button>
            </div>
            ${combined.length ? `
              <div style="display:flex; flex-direction:column; gap:6px;">
                ${combined.map((entry, idx) => {
                  const g = entry.game;
                  const img = g.logoUrl || g.iconUrl;
                  return `
                    <div class="home-pn-row">
                      ${img ? `<img class="game-mini-thumb" src="${esc(img)}" onclick="openGameDetails('${g.id}')" style="cursor:pointer;" />` : `<div class="game-mini-thumb" onclick="openGameDetails('${g.id}')" style="cursor:pointer;"></div>`}
                      <div style="flex:1; min-width:0; cursor:pointer;" onclick="openGameDetails('${g.id}')">
                        <div style="font-size:12.5px; font-weight:600; color:var(--text-strong); white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${esc(g.title)}</div>
                        <div style="font-size:11px; color:var(--dim);">${entry.queued ? 'Queued' : 'From Backlog'} &middot; ${g.liveTotal > 0 ? fmtHumanDur(g.liveTotal) : 'Unplayed'}</div>
                      </div>
                      <div style="display:flex; gap:4px; align-items:center; flex-shrink:0;">
                        ${g.launchPath && !g.exeMissing ? `<button class="btn play" style="padding:3px 9px; font-size:11px;" onclick="launchGame('${g.id}')">&#9654;</button>` : ''}
                        ${entry.queued && idx > 0 ? `<button class="btn ghost-sm" style="padding:2px 6px;" title="Move Up" onclick="reorderPlayNext('${g.id}', -1)">&#8593;</button>` : ''}
                        ${entry.queued && idx < explicitGames.length - 1 ? `<button class="btn ghost-sm" style="padding:2px 6px;" title="Move Down" onclick="reorderPlayNext('${g.id}', 1)">&#8595;</button>` : ''}
                        ${entry.queued
                          ? `<button class="btn ghost-sm" style="padding:2px 6px;" title="Remove from Play Next" onclick="togglePlayNext('${g.id}', 'remove')">&#10005;</button>`
                          : `<button class="btn ghost-sm" style="padding:2px 7px;" title="Pin into Queue" onclick="togglePlayNext('${g.id}', 'add')">+ Queue</button>`}
                      </div>
                    </div>`;
                }).join('')}
              </div>
            ` : `<div style="font-size:12.5px; color:var(--dim);">Your Play Next queue is empty. Click <strong>+ Add from Library</strong> or tag games as <strong>Backlog</strong> to line up what you want to play next.</div>`}
          </div>
          ${hidden.has('gaming_activity') ? '<div></div>' : renderHomeActivityPanel(weekSec, weekSess, topWeekGame, topWeekPair, weekDaysSec, byId)}
        </div>`;
    }

    if (secKey === 'gaming_activity') {
      // Rendered paired with play_next unless play_next is hidden
      if (!hidden.has('play_next')) return '';
      return renderHomeActivityPanel(weekSec, weekSess, topWeekGame, topWeekPair, weekDaysSec, byId);
    }
    return '';
  };

  const bodySectionsHtml = hp.sectionOrder.map(renderSection).join('');

  const recSectionHtml = (typeof renderHomeRecommendationsPanel === 'function' && allGames.length > 0 && !hidden.has('recommendations'))
    ? renderHomeRecommendationsPanel(allGames)
    : '';

  hv.innerHTML = `
    <div class="home-topbar">
      <div>
        <h2 style="font-size:16px; color:var(--text-strong); margin:0;">Home</h2>
        <div style="font-size:11.5px; color:var(--dim);">${esc(subMsg)}</div>
      </div>
      <div style="display:flex; gap:6px; flex-wrap:wrap;">
        <button class="btn ghost-sm" onclick="openAdvancedSearch()" title="Advanced Search (Ctrl+K)">Search</button>
        <button class="btn ghost-sm" onclick="openProfile()" title="Open Gaming Profile">${esc((appState.data.profile && (appState.data.profile.name || appState.data.profile.displayName)) || 'Profile')}</button>
        <button class="btn ghost-sm" onclick="toggleCompactMode()" title="Compact Mini Launcher">Compact</button>
        <button class="btn ghost-sm" onclick="openHomeCustomizeModal()">Personalize Home</button>
        <button class="btn ghost-sm" onclick="openModal()">+ Add Game</button>
        <button class="btn ghost-sm" onclick="runAutoScan()">Scan PC</button>
      </div>
    </div>
    ${heroHtml}
    ${bodySectionsHtml}
    ${recSectionHtml}
  `;
}

function renderHomeActivityPanel(weekSec, weekSess, topWeekGame, topWeekPair, weekDaysSec, byId) {
  const maxD = Math.max(60, ...weekDaysSec);
  const wdNames = ['M', 'T', 'W', 'T', 'F', 'S', 'S'];
  const recentHtml = weekSess.slice(0, 3).map(s => {
    const g = byId[s.gameId];
    return `
      <div style="display:flex; justify-content:space-between; font-size:11.5px; padding:4px 0; border-bottom:1px solid var(--border-glass);">
        <span style="color:var(--text); overflow:hidden; text-overflow:ellipsis; white-space:nowrap; cursor:pointer;" onclick="${g ? `openGameDetails('${g.id}')` : ''}">${esc(g ? g.title : 'Unknown Game')}</span>
        <span style="color:var(--green); font-weight:600; flex-shrink:0;">+${fmtHumanDur(s.durationSeconds)}</span>
      </div>`;
  }).join('');

  return `
    <div class="home-panel">
      <div class="home-panel-head">
        <span class="home-panel-title">Gaming Activity (This Week)</span>
        <button class="btn ghost-sm" style="padding:3px 9px; font-size:11.5px;" onclick="openStatistics('overview')">Statistics &rarr;</button>
      </div>
      <div style="display:grid; grid-template-columns:repeat(3,1fr); gap:8px;">
        <div><div style="font-size:10.5px; color:var(--dim); text-transform:uppercase;">This Week</div><strong style="font-size:15px; color:var(--text-strong);">${fmtHumanDur(weekSec)}</strong></div>
        <div><div style="font-size:10.5px; color:var(--dim); text-transform:uppercase;">Sessions</div><strong style="font-size:15px; color:var(--text-strong);">${weekSess.length}</strong></div>
        <div><div style="font-size:10.5px; color:var(--dim); text-transform:uppercase;">Top Game</div><strong style="font-size:13px; color:var(--text-strong); white-space:nowrap; overflow:hidden; text-overflow:ellipsis; display:block;" title="${esc(topWeekGame ? topWeekGame.title : '')}">${esc(topWeekGame ? topWeekGame.title : '—')}</strong></div>
      </div>
      <div style="display:flex; align-items:flex-end; gap:6px; height:42px; padding-top:4px;">
        ${weekDaysSec.map((sec, idx) => `
          <div style="flex:1; height:100%; display:flex; flex-direction:column; justify-content:flex-end; align-items:center; gap:2px;" title="${wdNames[idx]}: ${sec > 0 ? fmtHumanDur(sec) : '0m'}">
            <div style="width:100%; height:${sec > 0 ? Math.max(10, Math.round((sec / maxD) * 100)) : 0}%; background:var(--accent); border-radius:2px 2px 0 0;"></div>
            <span style="font-size:9.5px; color:var(--dim);">${wdNames[idx]}</span>
          </div>`).join('')}
      </div>
      <div>${recentHtml || '<div style="font-size:11.5px; color:var(--dim);">No sessions logged this week yet.</div>'}</div>
    </div>`;
}

// --- HOME PERSONALIZATION & REUSABLE GAME PICKER ---
function openHomeCustomizeModal() {
  const hp = getHomePrefsClean();
  const games = (appState.data.games || []);
  const featSel = document.getElementById('homeFeatSelect');
  featSel.innerHTML = `<option value="">Automatic (Running / Most Recent)</option>` +
    games.map(g => `<option value="${esc(g.id)}" ${hp.featuredGameId === g.id ? 'selected' : ''}>${esc(g.title)}</option>`).join('');
  document.getElementById('chkHomeShowQl').checked = !(hp.hiddenSections || []).includes('quick_launch');
  document.getElementById('inpHomeQlLimit').value = hp.limits.quickLaunch;
  document.getElementById('inpHomeContLimit').value = hp.limits.continuePlaying;
  document.getElementById('inpHomePnLimit').value = hp.limits.playNext;
  homeEditOrder = [...hp.sectionOrder];
  renderHomeOrderEditor(hp.hiddenSections || []);
  document.getElementById('homeCustomizeBackdrop').style.display = 'grid';
}

function renderHomeOrderEditor(hiddenArr) {
  const hiddenSet = new Set(hiddenArr);
  const el = document.getElementById('homeSectionOrderList');
  el.innerHTML = homeEditOrder.map((key, idx) => `
    <div style="display:flex; justify-content:space-between; align-items:center; padding:6px 9px; border-radius:var(--r-sm); border:1px solid var(--border-glass); background:var(--input-bg);">
      <label style="display:flex; align-items:center; gap:7px; font-size:12.5px; cursor:pointer;">
        <input type="checkbox" class="home-sec-vis" data-sec="${key}" ${!hiddenSet.has(key) ? 'checked' : ''} style="width:auto;" />
        <span>${esc(HOME_SECTION_LABELS[key] || key)}</span>
      </label>
      <div style="display:flex; gap:4px;">
        <button class="btn ghost-sm" style="padding:2px 7px;" ${idx === 0 ? 'disabled' : ''} onclick="moveHomeEditSection(${idx}, -1)">&#8593;</button>
        <button class="btn ghost-sm" style="padding:2px 7px;" ${idx === homeEditOrder.length - 1 ? 'disabled' : ''} onclick="moveHomeEditSection(${idx}, 1)">&#8595;</button>
      </div>
    </div>`).join('');
}

function moveHomeEditSection(idx, dir) {
  const curHidden = [...document.querySelectorAll('.home-sec-vis')].filter(c => !c.checked).map(c => c.dataset.sec);
  const nxt = idx + dir;
  if (nxt < 0 || nxt >= homeEditOrder.length) return;
  const tmp = homeEditOrder[idx];
  homeEditOrder[idx] = homeEditOrder[nxt];
  homeEditOrder[nxt] = tmp;
  renderHomeOrderEditor(curHidden);
}

function closeHomeCustomizeModal() {
  document.getElementById('homeCustomizeBackdrop').style.display = 'none';
}

async function saveHomePersonalization() {
  const hiddenSections = [...document.querySelectorAll('.home-sec-vis')].filter(c => !c.checked).map(c => c.dataset.sec);
  if (!document.getElementById('chkHomeShowQl').checked) hiddenSections.push('quick_launch');
  const nextPrefs = {
    featuredGameId: document.getElementById('homeFeatSelect').value,
    hiddenSections,
    sectionOrder: [...homeEditOrder],
    limits: {
      quickLaunch: Number(document.getElementById('inpHomeQlLimit').value || 6),
      continuePlaying: Number(document.getElementById('inpHomeContLimit').value || 4),
      playNext: Number(document.getElementById('inpHomePnLimit').value || 5)
    }
  };
  await updateSetting('homePrefs', nextPrefs);
  closeHomeCustomizeModal();
  renderHomeView();
  showToast('Saved Home layout!');
}

async function resetHomePersonalization() {
  await updateSetting('homePrefs', {
    featuredGameId: '',
    hiddenSections: [],
    sectionOrder: ['library_random', 'continue_playing', 'play_next', 'gaming_activity'],
    limits: { quickLaunch: 6, continuePlaying: 4, playNext: 5 }
  });
  closeHomeCustomizeModal();
  renderHomeView();
  showToast('Reset Home layout to defaults.');
}

function openHomePickerModal(mode = 'playNext') {
  homePickerMode = mode;
  document.getElementById('homePickerTitle').textContent =
    mode === 'playNext' ? 'Add / Remove Games in Play Next'
      : (mode === 'quickLaunch' ? 'Select Quick Launch Games' : 'Choose Featured Game');
  document.getElementById('homePickerSearch').value = '';
  renderHomePickerList();
  document.getElementById('homePickerBackdrop').style.display = 'grid';
}

function closeHomePickerModal() {
  document.getElementById('homePickerBackdrop').style.display = 'none';
}

function renderHomePickerList() {
  const q = document.getElementById('homePickerSearch').value.trim().toLowerCase();
  const games = (appState.data.games || []).filter(g => !q || g.title.toLowerCase().includes(q));
  const pnSet = new Set(appState.data.playNext || []);
  const qlSet = new Set(appState.data.quickLaunch || []);
  const hp = getHomePrefsClean();
  const el = document.getElementById('homePickerList');

  if (!games.length) {
    el.innerHTML = '<div style="font-size:12px; color:var(--dim); padding:8px;">No matching games in your library.</div>';
    return;
  }
  el.innerHTML = games.map(g => {
    let active = false;
    let btnLbl = 'Select';
    let clickFn = '';
    if (homePickerMode === 'playNext') {
      active = pnSet.has(g.id);
      btnLbl = active ? 'In Queue' : '+ Queue';
      clickFn = `togglePlayNext('${g.id}', 'toggle').then(renderHomePickerList)`;
    } else if (homePickerMode === 'quickLaunch') {
      active = qlSet.has(g.id);
      btnLbl = active ? 'Pinned' : '+ Pin';
      clickFn = `pinQuickLaunch('${g.id}', 'toggle').then(renderHomePickerList)`;
    } else {
      active = hp.featuredGameId === g.id;
      btnLbl = active ? 'Featured' : 'Feature';
      clickFn = `setHomeFeaturedGame('${active ? '' : g.id}'); closeHomePickerModal();`;
    }
    return `
      <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; padding:6px 8px; border-radius:var(--r-sm); border:1px solid var(--border-glass); background:var(--input-bg);">
        <span style="font-size:12.5px; font-weight:600; color:var(--text-strong); overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">${esc(g.title)}</span>
        <button class="btn ${active ? 'primary' : 'ghost-sm'}" style="padding:3px 10px; font-size:11px; flex-shrink:0;" onclick="${clickFn}">${btnLbl}</button>
      </div>`;
  }).join('');
}

// ==========================================
// COMPREHENSIVE STATISTICS SYSTEM (CACHED)
// ==========================================
let statsActiveTab = 'overview';
let statsRangeMode = '30d';
let statsCustomStart = '';
let statsCustomEnd = '';
let statsStreakWindow = '12w';
let statsMasteryFilter = 'all';
let statsMasterySort = 'playtime_desc';
let statsMasteryQuery = '';
let statsMilestoneFilter = 'all';
let statsSessQuery = '';
let statsSessGame = 'all';
let statsSessBucket = 'all';
let statsSessSort = 'date_desc';
let statsSessPage = 1;
let statsWrappedYear = new Date().getFullYear();
let statsWrappedSlide = 0;
let _statsCache = { key: '', model: null };

function localDateKey(dt) {
  const y = dt.getFullYear();
  const m = String(dt.getMonth() + 1).padStart(2, '0');
  const d = String(dt.getDate()).padStart(2, '0');
  return `${y}-${m}-${d}`;
}

function parseDateKeyLocal(key) {
  const parts = String(key || '').split('-').map(Number);
  if (parts.length !== 3 || parts.some(isNaN)) return null;
  return new Date(parts[0], parts[1] - 1, parts[2], 0, 0, 0, 0);
}

function addDaysKey(key, deltaDays) {
  const d = parseDateKeyLocal(key);
  if (!d) return key;
  d.setDate(d.getDate() + deltaDays);
  return localDateKey(d);
}

function formatShortDate(isoOrKey) {
  if (!isoOrKey) return '—';
  const d = isoOrKey.length === 10 ? parseDateKeyLocal(isoOrKey) : new Date(isoOrKey);
  if (!d || isNaN(d.getTime())) return '—';
  return d.toLocaleDateString(undefined, { month: 'short', day: 'numeric', year: 'numeric' });
}

function formatShortDayMonth(key) {
  const d = parseDateKeyLocal(key);
  if (!d) return key;
  return d.toLocaleDateString(undefined, { month: 'short', day: 'numeric' });
}

function openStatistics(tab = statsActiveTab || 'overview') {
  statsActiveTab = tab || 'overview';
  lastMainView = 'stats';
  selectedGameId = null;
  hideAllMainViews();
  document.getElementById('statsView').classList.add('open');
  renderFromCache();
  renderStatisticsView();
}

function closeStatistics() {
  document.getElementById('statsView').classList.remove('open');
  openHome();
}

function setStatsTab(tab) {
  statsActiveTab = tab;
  renderStatisticsView();
}

function setStatsRange(mode) {
  statsRangeMode = mode;
  if (mode === 'custom' && (!statsCustomStart || !statsCustomEnd)) {
    const now = new Date();
    statsCustomEnd = localDateKey(now);
    const prev = new Date(now);
    prev.setDate(prev.getDate() - 29);
    statsCustomStart = localDateKey(prev);
  }
  statsSessPage = 1;
  renderStatisticsView();
}

function updateStatsCustomRange() {
  const sEl = document.getElementById('statsDateStart');
  const eEl = document.getElementById('statsDateEnd');
  if (sEl) statsCustomStart = sEl.value;
  if (eEl) statsCustomEnd = eEl.value;
  statsRangeMode = 'custom';
  statsSessPage = 1;
  renderStatisticsView();
}

function getResolvedDateBounds(allSess) {
  const now = new Date();
  const todayKey = localDateKey(now);
  let startKey = todayKey;
  let endKey = todayKey;
  let label = 'Last 30 Days';

  if (statsRangeMode === 'week') {
    const dow = (now.getDay() + 6) % 7; // Monday = 0
    const s = new Date(now.getFullYear(), now.getMonth(), now.getDate() - dow);
    startKey = localDateKey(s);
    label = 'This Week';
  } else if (statsRangeMode === 'month') {
    const s = new Date(now.getFullYear(), now.getMonth(), 1);
    startKey = localDateKey(s);
    label = 'This Month';
  } else if (statsRangeMode === '30d') {
    const s = new Date(now.getFullYear(), now.getMonth(), now.getDate() - 29);
    startKey = localDateKey(s);
    label = 'Last 30 Days';
  } else if (statsRangeMode === 'year') {
    const s = new Date(now.getFullYear(), 0, 1);
    startKey = localDateKey(s);
    label = `This Year (${now.getFullYear()})`;
  } else if (statsRangeMode === 'custom') {
    startKey = statsCustomStart || todayKey;
    endKey = statsCustomEnd || todayKey;
    if (startKey > endKey) { const tmp = startKey; startKey = endKey; endKey = tmp; }
    label = `${formatShortDayMonth(startKey)} – ${formatShortDayMonth(endKey)}`;
  } else {
    // all time
    if (allSess.length) {
      let minTs = Infinity;
      allSess.forEach(s => { if (s.startMs < minTs) minTs = s.startMs; });
      startKey = isFinite(minTs) ? localDateKey(new Date(minTs)) : addDaysKey(todayKey, -29);
    } else {
      startKey = addDaysKey(todayKey, -29);
    }
    label = 'All Time';
  }

  const sDt = parseDateKeyLocal(startKey);
  const eDt = parseDateKeyLocal(endKey);
  const startMs = sDt ? sDt.getTime() : 0;
  const endMs = eDt ? (new Date(eDt.getFullYear(), eDt.getMonth(), eDt.getDate(), 23, 59, 59, 999).getTime()) : Date.now();
  return { startKey, endKey, startMs, endMs, label };
}

function getCleanMasteryThresholds(s) {
  const raw = (s && s.masteryThresholds) || {};
  const defs = { bronze: 1, silver: 10, gold: 25, platinum: 50, diamond: 100 };
  const out = {};
  let prev = 0;
  ['bronze', 'silver', 'gold', 'platinum', 'diamond'].forEach(k => {
    let v = Number(raw[k] ?? defs[k]);
    if (!isFinite(v) || v <= prev) v = Math.max(defs[k], prev + 1);
    out[k] = v;
    prev = v;
  });
  return out;
}

function getMasteryInfo(seconds, thresholds) {
  const hrs = (seconds || 0) / 3600;
  const order = [
    { key: 'bronze', name: 'Bronze', cls: 'tier-bronze', min: thresholds.bronze, next: thresholds.silver, nextName: 'Silver' },
    { key: 'silver', name: 'Silver', cls: 'tier-silver', min: thresholds.silver, next: thresholds.gold, nextName: 'Gold' },
    { key: 'gold', name: 'Gold', cls: 'tier-gold', min: thresholds.gold, next: thresholds.platinum, nextName: 'Platinum' },
    { key: 'platinum', name: 'Platinum', cls: 'tier-platinum', min: thresholds.platinum, next: thresholds.diamond, nextName: 'Diamond' },
    { key: 'diamond', name: 'Diamond', cls: 'tier-diamond', min: thresholds.diamond, next: null, nextName: null }
  ];
  for (let i = order.length - 1; i >= 0; i--) {
    if (hrs >= order[i].min) {
      const t = order[i];
      const pct = t.next ? Math.min(100, Math.max(0, Math.round(((hrs - t.min) / Math.max(0.01, t.next - t.min)) * 100))) : 100;
      return { ...t, hours: hrs, pct, rank: i + 1 };
    }
  }
  const pct = Math.min(100, Math.max(0, Math.round((hrs / Math.max(0.01, thresholds.bronze)) * 100)));
  return { key: 'unranked', name: 'Unranked', cls: 'tier-unranked', min: 0, next: thresholds.bronze, nextName: 'Bronze', hours: hrs, pct, rank: 0 };
}

function xpNeededForStep(level, baseXp) {
  return Math.max(10, Math.round(baseXp * Math.pow(Math.max(1, level), 1.25)));
}

function computeLevelFromXp(totalXp, baseXp) {
  let lvl = 1;
  let rem = Math.max(0, Math.floor(totalXp || 0));
  let step = xpNeededForStep(lvl, baseXp);
  while (rem >= step && lvl < 999) {
    rem -= step;
    lvl += 1;
    step = xpNeededForStep(lvl, baseXp);
  }
  const pct = step > 0 ? Math.min(100, Math.round((rem / step) * 100)) : 100;
  return { level: lvl, currentXp: rem, neededXp: step, pct };
}

function getDurationBucket(secs) {
  if (secs < 1800) return 'lt30';
  if (secs < 3600) return '30_60';
  if (secs < 7200) return '1_2h';
  if (secs < 14400) return '2_4h';
  return '4h_plus';
}

function getCachedStatsModel() {
  const s = getSettings();
  const games = (appState.data && appState.data.games) || [];
  const rawSessions = (appState.data && appState.data.sessions) || [];
  const thresholds = getCleanMasteryThresholds(s);
  const key = [
    appState.rev || 0,
    games.length,
    rawSessions.length,
    statsRangeMode,
    statsCustomStart,
    statsCustomEnd,
    s.xpEnabled !== false ? 1 : 0,
    s.xpPerMinute ?? 1,
    s.levelBaseXp ?? 100,
    s.streakMinMinutes ?? 5,
    JSON.stringify(thresholds)
  ].join('|');

  if (_statsCache.key === key && _statsCache.model) return _statsCache.model;

  const gameMap = {};
  games.forEach(g => { gameMap[g.id] = g; });

  // Validate & deduplicate sessions accurately
  const seenIds = new Set();
  const seenKeys = new Set();
  const nowLimit = Date.now() + 300000;
  const cleanSess = [];
  rawSessions.forEach(raw => {
    if (!raw || !raw.gameId) return;
    const dur = Math.round(Number(raw.durationSeconds || 0));
    if (!isFinite(dur) || dur <= 0) return;
    const stDt = new Date(raw.startTime);
    const stMs = stDt.getTime();
    if (isNaN(stMs) || stMs > nowLimit) return;
    const dedup = `${raw.gameId}|${String(raw.startTime).slice(0, 19)}|${dur}`;
    if ((raw.id && seenIds.has(raw.id)) || seenKeys.has(dedup)) return;
    if (raw.id) seenIds.add(raw.id);
    seenKeys.add(dedup);

    let endMs = 0;
    let endIso = '';
    if (raw.endTime) {
      const ed = new Date(raw.endTime);
      if (!isNaN(ed.getTime()) && ed.getTime() >= stMs) {
        endMs = ed.getTime();
        endIso = raw.endTime;
      }
    }
    const dayKey = localDateKey(stDt);
    cleanSess.push({
      id: raw.id || `s_${cleanSess.length}`,
      gameId: raw.gameId,
      startTime: raw.startTime,
      endTime: endIso,
      startMs: stMs,
      endMs,
      dayKey,
      durationSeconds: dur,
      sessionType: raw.sessionType || 'auto',
      autoPaused: Boolean(raw.autoPaused)
    });
  });

  // Sort newest first by default
  cleanSess.sort((a, b) => b.startMs - a.startMs);

  // Per-game lifetime totals + daily lifetime activity aggregation
  const sessSecByGame = {};
  const sessCountByGame = {};
  const dayStats = {}; // dayKey -> { seconds, sessions, gameIds: Set }
  let lifetimeSessionSeconds = 0;
  cleanSess.forEach(sess => {
    lifetimeSessionSeconds += sess.durationSeconds;
    sessSecByGame[sess.gameId] = (sessSecByGame[sess.gameId] || 0) + sess.durationSeconds;
    sessCountByGame[sess.gameId] = (sessCountByGame[sess.gameId] || 0) + 1;
    if (!dayStats[sess.dayKey]) dayStats[sess.dayKey] = { seconds: 0, sessions: 0, gameIds: new Set() };
    dayStats[sess.dayKey].seconds += sess.durationSeconds;
    dayStats[sess.dayKey].sessions += 1;
    dayStats[sess.dayKey].gameIds.add(sess.gameId);
  });

  // Streaks (lifetime, accurate local calendar days meeting minimum minutes threshold)
  const streakMinSec = Math.max(60, Number(s.streakMinMinutes ?? 5) * 60);
  const activeDaysAsc = Object.keys(dayStats)
    .filter(dk => dayStats[dk].seconds >= streakMinSec)
    .sort();
  const activeDaySet = new Set(activeDaysAsc);

  let longestStreak = 0;
  let longestStreakEnd = '';
  let runLen = 0;
  let prevDay = '';
  const streakEvents = []; // { threshold, dayKey }
  activeDaysAsc.forEach(dk => {
    if (prevDay && addDaysKey(prevDay, 1) === dk) runLen += 1;
    else runLen = 1;
    prevDay = dk;
    if (runLen > longestStreak) {
      longestStreak = runLen;
      longestStreakEnd = dk;
    }
    [3, 7, 14, 30].forEach(th => {
      if (runLen === th) streakEvents.push({ threshold: th, dayKey: dk });
    });
  });

  const todayKey = localDateKey(new Date());
  const yestKey = addDaysKey(todayKey, -1);
  let currentStreak = 0;
  let currentStreakStart = '';
  if (activeDaySet.has(todayKey) || activeDaySet.has(yestKey)) {
    let cursor = activeDaySet.has(todayKey) ? todayKey : yestKey;
    while (activeDaySet.has(cursor)) {
      currentStreak += 1;
      currentStreakStart = cursor;
      cursor = addDaysKey(cursor, -1);
    }
  }
  const lastActivitySess = cleanSess[0] || null;

  // XP & Progressive Level History (lifetime chronological)
  const xpEnabled = s.xpEnabled !== false;
  const xpRate = Number(s.xpPerMinute ?? 1);
  const baseXp = Number(s.levelBaseXp ?? 100);
  const chronoSess = [...cleanSess].sort((a, b) => a.startMs - b.startMs);
  let totalXp = 0;
  const levelHistory = [];
  let trackedLvl = 1;
  let xpStepRem = xpNeededForStep(1, baseXp);
  const sessionXpMap = {};
  chronoSess.forEach(sess => {
    const gained = xpEnabled ? Math.max(0, Math.round((sess.durationSeconds / 60) * xpRate)) : 0;
    sessionXpMap[sess.id] = gained;
    if (xpEnabled && gained > 0) {
      totalXp += gained;
      let pool = gained;
      while (pool >= xpStepRem && trackedLvl < 999) {
        pool -= xpStepRem;
        trackedLvl += 1;
        xpStepRem = xpNeededForStep(trackedLvl, baseXp);
        levelHistory.unshift({
          level: trackedLvl,
          date: sess.startTime,
          dayKey: sess.dayKey,
          gameId: sess.gameId,
          gameTitle: (gameMap[sess.gameId] && gameMap[sess.gameId].title) || 'Unknown Game'
        });
      }
      xpStepRem -= pool;
    }
  });
  const levelInfo = computeLevelFromXp(totalXp, baseXp);

  // Mastery (lifetime per game)
  const masteryGames = games.map(g => {
    const lifeSec = Math.max(Number(g.totalSeconds || 0), sessSecByGame[g.id] || 0);
    const tier = getMasteryInfo(lifeSec, thresholds);
    return {
      ...g,
      lifetimeSeconds: lifeSec,
      tier
    };
  });
  const tierCounts = { bronze: 0, silver: 0, gold: 0, platinum: 0, diamond: 0, unranked: 0 };
  const tierHours = { bronze: 0, silver: 0, gold: 0, platinum: 0, diamond: 0, unranked: 0 };
  masteryGames.forEach(mg => {
    tierCounts[mg.tier.key] += 1;
    tierHours[mg.tier.key] += mg.lifetimeSeconds / 3600;
  });

  // Real Chronological Milestones
  const firstGamePerHourTarget = {}; // hoursTarget -> { date, gameId, title }
  const runningGameSec = {};
  let cumHoursSec = 0;
  let cumCount = 0;
  const hourMilestonesFound = {}; // targetHours -> { date, gameId, title }
  const countMilestonesFound = {}; // targetCount -> { date, gameId, title }
  const marathonFound = {}; // targetHours -> { date, gameId, title, dur }

  chronoSess.forEach(sess => {
    const gTitle = (gameMap[sess.gameId] && gameMap[sess.gameId].title) || 'Unknown Game';
    cumCount += 1;
    cumHoursSec += sess.durationSeconds;
    runningGameSec[sess.gameId] = (runningGameSec[sess.gameId] || 0) + sess.durationSeconds;

    [1, 10, 50, 100, 500].forEach(cT => {
      if (cumCount >= cT && !countMilestonesFound[cT]) {
        countMilestonesFound[cT] = { date: sess.startTime, gameId: sess.gameId, title: gTitle };
      }
    });
    [10, 25, 50, 100, 250, 500, 1000].forEach(hT => {
      if (cumHoursSec >= hT * 3600 && !hourMilestonesFound[hT]) {
        hourMilestonesFound[hT] = { date: sess.startTime, gameId: sess.gameId, title: gTitle };
      }
    });
    [2, 4, 8].forEach(mH => {
      if (sess.durationSeconds >= mH * 3600 && !marathonFound[mH]) {
        marathonFound[mH] = { date: sess.startTime, gameId: sess.gameId, title: gTitle, dur: sess.durationSeconds };
      }
    });
    [10, 50, 100].forEach(gH => {
      if (runningGameSec[sess.gameId] >= gH * 3600 && !firstGamePerHourTarget[gH]) {
        firstGamePerHourTarget[gH] = { date: sess.startTime, gameId: sess.gameId, title: gTitle };
      }
    });
  });

  const sortedAddedGames = [...games].filter(g => g.addedAt).sort((a, b) => String(a.addedAt).localeCompare(String(b.addedAt)));
  const firstAdded = sortedAddedGames[0] || games[0] || null;
  const maxGameLifetime = masteryGames.reduce((m, g) => Math.max(m, g.lifetimeSeconds), 0);
  const longestEverSess = cleanSess.reduce((m, x) => Math.max(m, x.durationSeconds), 0);
  const totalGameHours = games.reduce((acc, g) => acc + Math.max(Number(g.totalSeconds || 0), sessSecByGame[g.id] || 0), 0) / 3600;
  const totalSessHours = lifetimeSessionSeconds / 3600;
  const maxHoursForMs = Math.max(totalSessHours, totalGameHours);

  const milestones = [];
  const pushMs = (id, icon, title, desc, unlocked, date, gameId, gameTitle, progressTxt) => {
    milestones.push({ id, icon, title, desc, unlocked: Boolean(unlocked), date: date || '', gameId: gameId || '', gameTitle: gameTitle || '', progressTxt: progressTxt || '' });
  };

  pushMs('lib_1', '🎮', 'First Game Added', 'Add your first game to ChronoPlay', games.length >= 1, firstAdded ? firstAdded.addedAt : '', firstAdded ? firstAdded.id : '', firstAdded ? firstAdded.title : '', `${games.length} / 1`);
  [5, 10, 25].forEach(cnt => {
    const gAt = sortedAddedGames[cnt - 1];
    pushMs(`lib_${cnt}`, '📚', `Library Builder (${cnt})`, `Build a library of ${cnt} games`, games.length >= cnt, gAt ? gAt.addedAt : '', gAt ? gAt.id : '', gAt ? gAt.title : '', `${Math.min(games.length, cnt)} / ${cnt}`);
  });
  pushMs('sess_1', '▶', 'First Gaming Session', 'Complete your first tracked gaming session', Boolean(countMilestonesFound[1]), countMilestonesFound[1]?.date, countMilestonesFound[1]?.gameId, countMilestonesFound[1]?.title, `${Math.min(cleanSess.length, 1)} / 1`);
  [10, 50, 100, 500].forEach(cnt => {
    const hit = countMilestonesFound[cnt];
    pushMs(`sess_${cnt}`, '🕹', `${cnt} Gaming Sessions`, `Record ${cnt} completed gaming sessions`, Boolean(hit), hit?.date, hit?.gameId, hit?.title, `${Math.min(cleanSess.length, cnt)} / ${cnt}`);
  });
  [10, 25, 50, 100, 250, 500, 1000].forEach(hr => {
    const hit = hourMilestonesFound[hr];
    pushMs(`hrs_${hr}`, '⏱', `${hr} Hours Played`, `Reach ${hr.toLocaleString()} cumulative hours played`, Boolean(hit), hit?.date, hit?.gameId, hit?.title, `${Math.min(Math.floor(totalSessHours), hr)} / ${hr}h`);
  });
  [
    [2, 'Deep Focus', 'Complete a single session lasting 2+ hours'],
    [4, 'Marathon Gamer', 'Complete a single session lasting 4+ hours'],
    [8, 'Endurance Run', 'Complete a single session lasting 8+ hours']
  ].forEach(([mh, mTitle, mDesc]) => {
    const hit = marathonFound[mh];
    pushMs(`mar_${mh}`, '🔥', mTitle, mDesc, Boolean(hit), hit?.date, hit?.gameId, hit?.title, hit ? fmtHumanDur(hit.dur) : `${fmtHumanDur(longestEverSess)} / ${mh}h`);
  });
  [3, 7, 14, 30].forEach(st => {
    const hit = streakEvents.find(e => e.threshold === st);
    pushMs(`str_${st}`, '📅', `${st}-Day Streak`, `Play on ${st} consecutive calendar days`, Boolean(hit), hit?.dayKey, '', '', `${Math.min(longestStreak, st)} / ${st}d`);
  });
  [
    [10, 'Committed Player', 'Play any single game for 10+ hours'],
    [50, 'Dedicated Veteran', 'Play any single game for 50+ hours'],
    [100, 'Century Master', 'Reach 100+ hours in a single game']
  ].forEach(([gh, gTitle, gDesc]) => {
    const hit = firstGamePerHourTarget[gh];
    pushMs(`g_${gh}`, '🏆', gTitle, gDesc, Boolean(hit), hit?.date, hit?.gameId, hit?.title, hit ? hit.title : `${(maxGameLifetime / 3600).toFixed(1)} / ${gh}h`);
  });

  const unlockedMilestones = milestones.filter(m => m.unlocked).sort((a, b) => String(b.date).localeCompare(String(a.date)));

  // Date-range filtered statistics
  const bounds = getResolvedDateBounds(cleanSess);
  const periodSess = cleanSess.filter(sess => sess.startMs >= bounds.startMs && sess.startMs <= bounds.endMs);
  let periodSeconds = 0;
  let periodXp = 0;
  const periodByGame = {};
  const periodByDay = {};
  const lengthBuckets = { lt30: 0, '30_60': 0, '1_2h': 0, '2_4h': 0, '4h_plus': 0 };

  periodSess.forEach(sess => {
    periodSeconds += sess.durationSeconds;
    periodXp += sessionXpMap[sess.id] || 0;
    if (!periodByGame[sess.gameId]) periodByGame[sess.gameId] = { gameId: sess.gameId, seconds: 0, sessions: 0 };
    periodByGame[sess.gameId].seconds += sess.durationSeconds;
    periodByGame[sess.gameId].sessions += 1;
    if (!periodByDay[sess.dayKey]) periodByDay[sess.dayKey] = { seconds: 0, sessions: 0 };
    periodByDay[sess.dayKey].seconds += sess.durationSeconds;
    periodByDay[sess.dayKey].sessions += 1;
    lengthBuckets[getDurationBucket(sess.durationSeconds)] += 1;
  });

  const topGamesPeriod = Object.values(periodByGame)
    .map(pg => ({
      ...pg,
      game: gameMap[pg.gameId] || null,
      title: (gameMap[pg.gameId] && gameMap[pg.gameId].title) || 'Unknown Game',
      img: gameMap[pg.gameId] ? (gameMap[pg.gameId].logoUrl || gameMap[pg.gameId].iconUrl || '') : '',
      sharePct: periodSeconds > 0 ? Math.round((pg.seconds / periodSeconds) * 1000) / 10 : 0
    }))
    .sort((a, b) => b.seconds - a.seconds);

  // Build daily activity points across resolved date range (no fabricated zeros)
  const startDay = parseDateKeyLocal(bounds.startKey);
  const endDay = parseDateKeyLocal(bounds.endKey);
  const spanDays = (startDay && endDay) ? Math.max(1, Math.round((endDay - startDay) / 86400000) + 1) : 30;
  const dailyPoints = [];
  if (spanDays <= 92) {
    let cur = bounds.startKey;
    for (let i = 0; i < spanDays; i++) {
      const ds = periodByDay[cur] || { seconds: 0, sessions: 0 };
      dailyPoints.push({ key: cur, label: formatShortDayMonth(cur), seconds: ds.seconds, sessions: ds.sessions });
      cur = addDaysKey(cur, 1);
    }
  } else {
    // Group cleanly into weeks or months when > 92 days
    const useMonths = spanDays > 380;
    const bucketMap = {};
    let cur = bounds.startKey;
    for (let i = 0; i < Math.min(spanDays, 1825); i++) {
      const bKey = useMonths ? cur.slice(0, 7) : (() => {
        const d = parseDateKeyLocal(cur);
        const dow = (d.getDay() + 6) % 7;
        d.setDate(d.getDate() - dow);
        return localDateKey(d);
      })();
      if (!bucketMap[bKey]) bucketMap[bKey] = { key: bKey, label: useMonths ? bKey : formatShortDayMonth(bKey), seconds: 0, sessions: 0 };
      const ds = periodByDay[cur];
      if (ds) {
        bucketMap[bKey].seconds += ds.seconds;
        bucketMap[bKey].sessions += ds.sessions;
      }
      cur = addDaysKey(cur, 1);
    }
    Object.values(bucketMap).forEach(pt => dailyPoints.push(pt));
  }

  const totalLifetimeHoursSec = games.reduce((acc, g) => acc + Math.max(Number(g.totalSeconds || 0), sessSecByGame[g.id] || 0), 0);

  const model = {
    bounds,
    cleanSess,
    periodSess,
    gameMap,
    dayStats,
    activeDaysAsc,
    activeDaySet,
    streakMinSec,
    currentStreak,
    longestStreak,
    longestStreakEnd,
    currentStreakStart,
    lastActivitySess,
    xpEnabled,
    xpRate,
    baseXp,
    totalXp,
    periodXp,
    levelInfo,
    levelHistory,
    sessionXpMap,
    thresholds,
    masteryGames,
    tierCounts,
    tierHours,
    milestones,
    unlockedMilestones,
    periodSeconds,
    totalLifetimeSeconds: Math.max(totalLifetimeHoursSec, lifetimeSessionSeconds),
    gamesPlayedCount: topGamesPeriod.length,
    topGamesPeriod,
    mostPlayedPeriod: topGamesPeriod[0] || null,
    dailyPoints,
    spanDays,
    lengthBuckets
  };
  _statsCache = { key, model };
  return model;
}

function buildHeatmapHtml(model, weeksCount = 16, explicitYear = null) {
  const today = new Date();
  const todayKey = localDateKey(today);
  let endDate = new Date(today.getFullYear(), today.getMonth(), today.getDate());
  let startDate = new Date(endDate);
  if (explicitYear) {
    startDate = new Date(explicitYear, 0, 1);
    endDate = new Date(explicitYear, 11, 31);
  } else {
    startDate.setDate(endDate.getDate() - (weeksCount * 7 - 1));
  }
  // Align start back to Monday
  const startDow = (startDate.getDay() + 6) % 7;
  const gridStart = new Date(startDate);
  gridStart.setDate(gridStart.getDate() - startDow);

  const maxDaySec = Math.max(3600, ...Object.values(model.dayStats).map(d => d.seconds));
  const weeks = [];
  let cur = new Date(gridStart);
  while (cur <= endDate) {
    const col = [];
    for (let i = 0; i < 7; i++) {
      const k = localDateKey(cur);
      const inBounds = cur >= startDate && cur <= endDate && k <= todayKey;
      const ds = model.dayStats[k];
      let lvl = 0;
      if (inBounds && ds && ds.seconds > 0) {
        if (ds.seconds < 1800) lvl = 1;
        else if (ds.seconds < 5400) lvl = 2;
        else if (ds.seconds < 10800) lvl = 3;
        else lvl = 4;
      }
      const tip = ds && inBounds
        ? `${formatShortDate(k)} • ${fmtHumanDur(ds.seconds)} • ${ds.gameIds.size} game(s) • ${ds.sessions} session(s)`
        : `${formatShortDate(k)} • No recorded playtime`;
      col.push(`<div class="hm-cell ${weeksCount > 20 || explicitYear ? '' : 'lg'} ${inBounds ? '' : 'out'}" data-lvl="${lvl}" title="${esc(tip)}"></div>`);
      cur.setDate(cur.getDate() + 1);
    }
    weeks.push(`<div class="hm-week">${col.join('')}</div>`);
  }

  return `
    <div class="hm-outer">
      <div class="hm-grid">${weeks.join('')}</div>
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:6px;">
        <span style="font-size:11px; color:var(--dim);">Active day requires &ge; ${Math.round(model.streakMinSec / 60)}m recorded play</span>
        <div class="hm-legend">
          <span>Less</span>
          <span class="hm-cell" data-lvl="0" title="0m"></span>
          <span class="hm-cell" data-lvl="1" title="< 30m"></span>
          <span class="hm-cell" data-lvl="2" title="30m – 1.5h"></span>
          <span class="hm-cell" data-lvl="3" title="1.5h – 3h"></span>
          <span class="hm-cell" data-lvl="4" title="3h+"></span>
          <span>More</span>
        </div>
      </div>
    </div>`;
}

function renderStatisticsView() {
  const sv = document.getElementById('statsView');
  if (!sv) return;
  const m = getCachedStatsModel();
  const rangeBtn = (id, label) => `<button class="range-pill ${statsRangeMode === id ? 'active' : ''}" onclick="setStatsRange('${id}')">${label}</button>`;
  const subBtn = (id, label) => `<button class="stats-sub-btn ${statsActiveTab === id ? 'active' : ''}" onclick="setStatsTab('${id}')">${label}</button>`;

  let bodyHtml = '';
  if (statsActiveTab === 'overview') bodyHtml = renderStatsOverview(m);
  else if (statsActiveTab === 'streaks') bodyHtml = renderStatsStreaks(m);
  else if (statsActiveTab === 'xp') bodyHtml = renderStatsXp(m);
  else if (statsActiveTab === 'mastery') bodyHtml = renderStatsMastery(m);
  else if (statsActiveTab === 'milestones') bodyHtml = renderStatsMilestones(m);
  else if (statsActiveTab === 'sessions') bodyHtml = renderStatsSessions(m);
  else bodyHtml = renderStatsWrapped(m);

  sv.innerHTML = `
    <div class="stats-header">
      <div style="display:flex; align-items:center; gap:10px;">
        <button class="btn ghost-sm" onclick="closeStatistics()">&larr; Library</button>
        <div>
          <h2 style="font-size:16px; color:var(--text-strong); margin:0;">Statistics</h2>
          <div style="font-size:11.5px; color:var(--dim);">Range: ${esc(m.bounds.label)} &middot; Lifetime stats stay unaffected by date filters</div>
        </div>
      </div>
      <div class="stats-range-bar">
        ${rangeBtn('week', 'This Week')}
        ${rangeBtn('month', 'This Month')}
        ${rangeBtn('30d', 'Last 30 Days')}
        ${rangeBtn('year', 'This Year')}
        ${rangeBtn('all', 'All Time')}
        ${rangeBtn('custom', 'Custom')}
        ${statsRangeMode === 'custom' ? `
          <input id="statsDateStart" type="date" class="range-date-inp" value="${esc(m.bounds.startKey)}" onchange="updateStatsCustomRange()" />
          <span style="font-size:11px; color:var(--dim);">to</span>
          <input id="statsDateEnd" type="date" class="range-date-inp" value="${esc(m.bounds.endKey)}" onchange="updateStatsCustomRange()" />
        ` : ''}
        <button class="btn primary" style="padding:4px 10px; font-size:11.5px; margin-left:4px;" onclick="setStatsTab('wrapped')">My Wrapped</button>
      </div>
    </div>

    <div class="stats-subnav">
      ${subBtn('overview', 'Overview')}
      ${subBtn('streaks', 'Streaks')}
      ${subBtn('xp', 'Level & XP')}
      ${subBtn('mastery', 'Mastery')}
      ${subBtn('milestones', 'Milestones')}
      ${subBtn('sessions', 'Sessions')}
      ${subBtn('wrapped', 'My Wrapped')}
    </div>

    ${bodyHtml}
  `;
}

function renderStatsOverview(m) {
  const avgSess = m.periodSess.length ? Math.round(m.periodSeconds / m.periodSess.length) : 0;
  const maxBarSec = Math.max(60, ...m.dailyPoints.map(p => p.seconds));
  const barsHtml = m.dailyPoints.map(pt => {
    const pct = pt.seconds > 0 ? Math.max(4, Math.round((pt.seconds / maxBarSec) * 100)) : 0;
    const tip = pt.seconds > 0
      ? `${pt.label}: ${fmtHumanDur(pt.seconds)} (${pt.sessions} session${pt.sessions === 1 ? '' : 's'})`
      : `${pt.label}: No recorded activity`;
    return `<div class="act-col" title="${esc(tip)}"><div class="act-bar" style="height:${pct}%;"></div></div>`;
  }).join('');

  const startLbl = m.dailyPoints.length ? m.dailyPoints[0].label : '';
  const midLbl = m.dailyPoints.length > 2 ? m.dailyPoints[Math.floor(m.dailyPoints.length / 2)].label : '';
  const endLbl = m.dailyPoints.length > 1 ? m.dailyPoints[m.dailyPoints.length - 1].label : '';

  const tierOrder = [
    ['diamond', 'Diamond', `${m.thresholds.diamond}h+`],
    ['platinum', 'Platinum', `${m.thresholds.platinum}–${m.thresholds.diamond}h`],
    ['gold', 'Gold', `${m.thresholds.gold}–${m.thresholds.platinum}h`],
    ['silver', 'Silver', `${m.thresholds.silver}–${m.thresholds.gold}h`],
    ['bronze', 'Bronze', `${m.thresholds.bronze}–${m.thresholds.silver}h`]
  ];
  const totalMasteryRanked = Math.max(1, tierOrder.reduce((a, [k]) => a + (m.tierCounts[k] || 0), 0));
  const tierBarsHtml = tierOrder.map(([k, name, rng]) => {
    const c = m.tierCounts[k] || 0;
    const pct = Math.round((c / totalMasteryRanked) * 100);
    return `
      <div class="stat-bar-row">
        <span class="tier-badge tier-${k}" style="min-width:74px; justify-content:center;">${name}</span>
        <div class="stat-bar-track"><div class="stat-bar-fill" style="width:${c ? Math.max(4, pct) : 0}%"></div></div>
        <span style="font-size:11.5px; color:var(--muted); min-width:58px; text-align:right;">${c} (${rng})</span>
      </div>`;
  }).join('');

  const topGamesHtml = m.topGamesPeriod.length ? m.topGamesPeriod.slice(0, 5).map(pg => `
    <div class="game-mini-row" onclick="${pg.game ? `openGameDetails('${pg.gameId}')` : ''}">
      ${pg.img ? `<img class="game-mini-thumb" src="${esc(pg.img)}" />` : `<div class="game-mini-thumb"></div>`}
      <div style="flex:1; min-width:0;">
        <div style="font-size:12.5px; font-weight:600; color:var(--text-strong); white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${esc(pg.title)}</div>
        <div style="font-size:11px; color:var(--dim);">${pg.sessions} session(s)</div>
      </div>
      <div style="text-align:right; flex-shrink:0;">
        <div style="font-size:12px; font-weight:700; color:var(--text-strong);">${fmtHumanDur(pg.seconds)}</div>
        <div style="font-size:10.5px; color:var(--accent);">${pg.sharePct}%</div>
      </div>
    </div>`).join('') : '<div style="font-size:12px; color:var(--dim);">No recorded playtime in this date range.</div>';

  const recentMsHtml = m.unlockedMilestones.length ? m.unlockedMilestones.slice(0, 4).map(ms => `
    <div class="ms-card unlocked" style="padding:7px 9px; cursor:pointer;" onclick="setStatsTab('milestones')">
      <div class="ms-ico" style="width:26px; height:26px; font-size:13px;">${ms.icon}</div>
      <div style="min-width:0; flex:1;">
        <div style="font-size:12.5px; font-weight:600; color:var(--text-strong);">${esc(ms.title)}</div>
        <div style="font-size:11px; color:var(--dim);">${ms.gameTitle ? esc(ms.gameTitle) + ' · ' : ''}${formatShortDate(ms.date)}</div>
      </div>
    </div>`).join('') : '<div style="font-size:12px; color:var(--dim);">Milestones unlock automatically as you build your library and record sessions.</div>';

  const lenDefs = [
    ['lt30', '< 30 min'],
    ['30_60', '30m – 1h'],
    ['1_2h', '1h – 2h'],
    ['2_4h', '2h – 4h'],
    ['4h_plus', '4h+']
  ];
  const maxLenCnt = Math.max(1, ...lenDefs.map(([k]) => m.lengthBuckets[k] || 0));
  const lenHtml = lenDefs.map(([k, lbl]) => {
    const cnt = m.lengthBuckets[k] || 0;
    const pct = cnt ? Math.max(4, Math.round((cnt / maxLenCnt) * 100)) : 0;
    return `
      <div class="stat-bar-row">
        <span style="min-width:74px; font-size:11.5px; color:var(--muted);">${lbl}</span>
        <div class="stat-bar-track"><div class="stat-bar-fill" style="width:${pct}%"></div></div>
        <span style="min-width:34px; text-align:right; font-weight:600; font-size:11.5px;">${cnt}</span>
      </div>`;
  }).join('');

  const recentSessHtml = m.periodSess.length ? m.periodSess.slice(0, 6).map(sess => {
    const g = m.gameMap[sess.gameId];
    const thumb = g ? (g.logoUrl || g.iconUrl || '') : '';
    const stTime = new Date(sess.startTime).toLocaleTimeString(undefined, { hour: '2-digit', minute: '2-digit' });
    const edTime = sess.endTime ? new Date(sess.endTime).toLocaleTimeString(undefined, { hour: '2-digit', minute: '2-digit' }) : '';
    return `
      <div class="game-mini-row" onclick="${g ? `openGameDetails('${g.id}')` : `openSessionDetailModal('${sess.id}')`}">
        ${thumb ? `<img class="game-mini-thumb" src="${esc(thumb)}" />` : `<div class="game-mini-thumb"></div>`}
        <div style="flex:1; min-width:0;">
          <div style="font-size:12.5px; font-weight:600; color:var(--text-strong); white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${esc(g ? g.title : 'Unknown Game')}</div>
          <div style="font-size:11px; color:var(--dim);">${formatShortDate(sess.dayKey)} · ${stTime}${edTime ? ' – ' + edTime : ''}</div>
        </div>
        <div class="session-badge">${fmtHumanDur(sess.durationSeconds)}</div>
      </div>`;
  }).join('') : '<div style="font-size:12px; color:var(--dim);">No recorded sessions in this date range.</div>';

  return `
    <div class="stats-kpi-grid">
      <div class="stats-kpi">
        <div class="stats-kpi-lbl">Period Playtime</div>
        <div class="stats-kpi-val">${fmtHumanDur(m.periodSeconds)}</div>
        <div class="stats-kpi-sub">Lifetime: ${fmtHumanDur(m.totalLifetimeSeconds)}</div>
      </div>
      <div class="stats-kpi">
        <div class="stats-kpi-lbl">Games Played</div>
        <div class="stats-kpi-val">${m.gamesPlayedCount}</div>
        <div class="stats-kpi-sub">${(appState.data.games || []).length} total in library</div>
      </div>
      <div class="stats-kpi">
        <div class="stats-kpi-lbl">Gaming Sessions</div>
        <div class="stats-kpi-val">${m.periodSess.length}</div>
        <div class="stats-kpi-sub">${avgSess ? `Avg: ${fmtHumanDur(avgSess)}` : 'No sessions yet'}</div>
      </div>
      <div class="stats-kpi ${m.mostPlayedPeriod && m.mostPlayedPeriod.game ? 'clickable' : ''}" onclick="${m.mostPlayedPeriod && m.mostPlayedPeriod.game ? `openGameDetails('${m.mostPlayedPeriod.gameId}')` : ''}">
        <div class="stats-kpi-lbl">Most Played (Period)</div>
        <div class="stats-kpi-val" style="font-size:15px;">${esc(m.mostPlayedPeriod ? m.mostPlayedPeriod.title : '—')}</div>
        <div class="stats-kpi-sub">${m.mostPlayedPeriod ? `${fmtHumanDur(m.mostPlayedPeriod.seconds)} (${m.mostPlayedPeriod.sharePct}%)` : 'No play recorded'}</div>
      </div>
    </div>

    <div class="stats-panel">
      <div class="stats-panel-head">
        <span class="stats-panel-title">Play Activity (${esc(m.bounds.label)})</span>
        <span style="font-size:11px; color:var(--dim);">${m.spanDays > 92 ? (m.spanDays > 380 ? 'Monthly buckets' : 'Weekly buckets') : 'Daily hours & minutes'} · Hover bars for details</span>
      </div>
      <div class="act-chart">${barsHtml}</div>
      <div class="act-labels"><span>${esc(startLbl)}</span><span>${esc(midLbl)}</span><span>${esc(endLbl)}</span></div>
    </div>

    <div class="stats-grid-2">
      <div class="stats-panel">
        <div class="stats-panel-head">
          <span class="stats-panel-title">A. Streaks &amp; Activity (Lifetime)</span>
          <button class="btn ghost-sm" style="padding:3px 8px; font-size:11px;" onclick="setStatsTab('streaks')">Open Streaks &rarr;</button>
        </div>
        <div style="display:flex; gap:14px; flex-wrap:wrap; font-size:12px;">
          <div><span style="color:var(--dim);">Current:</span> <strong style="color:var(--text-strong);">${m.currentStreak}d</strong></div>
          <div><span style="color:var(--dim);">Longest:</span> <strong style="color:var(--text-strong);">${m.longestStreak}d</strong></div>
          <div><span style="color:var(--dim);">Started:</span> <strong style="color:var(--text-strong);">${m.currentStreakStart ? formatShortDate(m.currentStreakStart) : '—'}</strong></div>
        </div>
        ${buildHeatmapHtml(m, 16)}
      </div>

      <div style="display:flex; flex-direction:column; gap:10px;">
        <div class="stats-panel">
          <div class="stats-panel-head">
            <span class="stats-panel-title">B. Mastery Tiers (Lifetime)</span>
            <button class="btn ghost-sm" style="padding:3px 8px; font-size:11px;" onclick="setStatsTab('mastery')">View All &rarr;</button>
          </div>
          ${tierBarsHtml}
        </div>

        <div class="stats-panel">
          <div class="stats-panel-head">
            <span class="stats-panel-title">C. Level &amp; XP (Lifetime)</span>
            <button class="btn ghost-sm" style="padding:3px 8px; font-size:11px;" onclick="setStatsTab('xp')">Details &rarr;</button>
          </div>
          ${m.xpEnabled ? `
            <div style="display:flex; justify-content:space-between; align-items:center;">
              <div><strong style="font-size:15px; color:var(--text-strong);">Level ${m.levelInfo.level}</strong> <span style="font-size:12px; color:var(--muted);">(${m.totalXp.toLocaleString()} Total XP)</span></div>
              <span style="font-size:11.5px; color:var(--accent); font-weight:600;">+${m.periodXp.toLocaleString()} XP in period</span>
            </div>
            <div class="stat-bar-track" style="height:8px;"><div class="stat-bar-fill" style="width:${m.levelInfo.pct}%"></div></div>
            <div style="font-size:11px; color:var(--dim);">${m.levelInfo.currentXp.toLocaleString()} / ${m.levelInfo.neededXp.toLocaleString()} XP to Level ${m.levelInfo.level + 1} (${m.levelInfo.pct}%)</div>
          ` : '<div style="font-size:12px; color:var(--dim);">XP system is disabled in Settings &rarr; Tracking.</div>'}
        </div>
      </div>
    </div>

    <div class="stats-grid-2">
      <div class="stats-panel">
        <div class="stats-panel-head">
          <span class="stats-panel-title">D. Top Games (${esc(m.bounds.label)})</span>
        </div>
        <div style="display:flex; flex-direction:column; gap:6px;">${topGamesHtml}</div>
      </div>

      <div class="stats-panel">
        <div class="stats-panel-head">
          <span class="stats-panel-title">E. Recent Milestones</span>
          <button class="btn ghost-sm" style="padding:3px 8px; font-size:11px;" onclick="setStatsTab('milestones')">All (${m.unlockedMilestones.length}/${m.milestones.length}) &rarr;</button>
        </div>
        <div style="display:flex; flex-direction:column; gap:6px;">${recentMsHtml}</div>
      </div>
    </div>

    <div class="stats-grid-2">
      <div class="stats-panel">
        <div class="stats-panel-head">
          <span class="stats-panel-title">F. Session Length Distribution</span>
          <span style="font-size:11px; color:var(--dim);">${m.periodSess.length} session(s)</span>
        </div>
        <div style="display:flex; flex-direction:column; gap:7px;">${lenHtml}</div>
      </div>

      <div class="stats-panel">
        <div class="stats-panel-head">
          <span class="stats-panel-title">G. Recent Session History</span>
          <button class="btn ghost-sm" style="padding:3px 8px; font-size:11px;" onclick="setStatsTab('sessions')">All Sessions &rarr;</button>
        </div>
        <div style="display:flex; flex-direction:column; gap:6px;">${recentSessHtml}</div>
      </div>
    </div>`;
}

function renderStatsStreaks(m) {
  const activeInPeriod = Object.keys(m.dayStats).filter(dk => {
    const dt = parseDateKeyLocal(dk);
    return dt && dt.getTime() >= m.bounds.startMs && dt.getTime() <= m.bounds.endMs && m.dayStats[dk].seconds >= m.streakMinSec;
  }).length;
  const lastGame = m.lastActivitySess ? m.gameMap[m.lastActivitySess.gameId] : null;
  const curYear = new Date().getFullYear();
  const years = [...new Set([curYear, ...m.activeDaysAsc.map(k => Number(k.slice(0, 4)))])].sort((a, b) => b - a);
  const explicitYear = statsStreakWindow.startsWith('year:') ? Number(statsStreakWindow.split(':')[1]) : null;
  const weeksCnt = statsStreakWindow === '26w' ? 26 : 12;

  return `
    <div class="stats-kpi-grid">
      <div class="stats-kpi"><div class="stats-kpi-lbl">Current Streak</div><div class="stats-kpi-val">${m.currentStreak} day(s)</div><div class="stats-kpi-sub">${m.currentStreak ? `Started ${formatShortDate(m.currentStreakStart)}` : 'No active streak today/yesterday'}</div></div>
      <div class="stats-kpi"><div class="stats-kpi-lbl">Longest Streak</div><div class="stats-kpi-val">${m.longestStreak} day(s)</div><div class="stats-kpi-sub">${m.longestStreakEnd ? `Ended ${formatShortDate(m.longestStreakEnd)}` : '—'}</div></div>
      <div class="stats-kpi"><div class="stats-kpi-lbl">Total Active Days</div><div class="stats-kpi-val">${m.activeDaysAsc.length}</div><div class="stats-kpi-sub">${activeInPeriod} in ${esc(m.bounds.label)}</div></div>
      <div class="stats-kpi"><div class="stats-kpi-lbl">Last Activity</div><div class="stats-kpi-val" style="font-size:15px;">${m.lastActivitySess ? formatShortDate(m.lastActivitySess.dayKey) : '—'}</div><div class="stats-kpi-sub">${lastGame ? esc(lastGame.title) : 'No sessions recorded'}</div></div>
    </div>

    <div class="stats-panel">
      <div class="stats-panel-head">
        <span class="stats-panel-title">Gaming Activity Heatmap</span>
        <div style="display:flex; gap:5px; flex-wrap:wrap;">
          <button class="range-pill ${statsStreakWindow === '12w' ? 'active' : ''}" onclick="statsStreakWindow='12w'; renderStatisticsView();">Last 12 Weeks</button>
          <button class="range-pill ${statsStreakWindow === '26w' ? 'active' : ''}" onclick="statsStreakWindow='26w'; renderStatisticsView();">Last 6 Months</button>
          ${years.slice(0, 4).map(y => `<button class="range-pill ${statsStreakWindow === 'year:' + y ? 'active' : ''}" onclick="statsStreakWindow='year:${y}'; renderStatisticsView();">${y}</button>`).join('')}
        </div>
      </div>
      ${buildHeatmapHtml(m, weeksCnt, explicitYear)}
    </div>

    <div class="stats-panel">
      <span class="stats-panel-title">Streak Calculation Rules</span>
      <div style="font-size:12px; color:var(--muted); line-height:1.5;">
        A calendar day (in your local timezone) counts as an active gaming day when cumulative valid session duration reaches at least <strong>${Math.round(m.streakMinSec / 60)} minute(s)</strong> (configurable in Settings &rarr; Tracking). Days with zero recorded playtime never extend a streak.
      </div>
    </div>`;
}

function renderStatsXp(m) {
  if (!m.xpEnabled) {
    return `
      <div class="stats-panel" style="align-items:flex-start;">
        <span class="stats-panel-title">Level &amp; XP Progression is Disabled</span>
        <p style="font-size:12.5px; color:var(--muted); margin:0;">All core playtime, streak, mastery, milestone, and session statistics remain active. You can enable XP anytime in Settings &rarr; Tracking.</p>
        <button class="btn primary" onclick="openSettings('tracking')">Open Tracking Settings</button>
      </div>`;
  }
  const recentGainsHtml = m.periodSess.length ? m.periodSess.slice(0, 20).map(sess => {
    const g = m.gameMap[sess.gameId];
    const xp = m.sessionXpMap[sess.id] || 0;
    return `
      <div class="game-mini-row" onclick="${g ? `openGameDetails('${g.id}')` : ''}">
        <div style="flex:1; min-width:0;">
          <div style="font-size:12.5px; font-weight:600; color:var(--text-strong);">${esc(g ? g.title : 'Unknown Game')}</div>
          <div style="font-size:11px; color:var(--dim);">${formatShortDate(sess.dayKey)} · ${fmtHumanDur(sess.durationSeconds)}</div>
        </div>
        <div class="session-badge">+${xp.toLocaleString()} XP</div>
      </div>`;
  }).join('') : '<div style="font-size:12px; color:var(--dim);">No XP earned in this selected period.</div>';

  const lvlHistHtml = m.levelHistory.length ? m.levelHistory.slice(0, 20).map(lv => `
    <div class="game-mini-row" onclick="${m.gameMap[lv.gameId] ? `openGameDetails('${lv.gameId}')` : ''}">
      <span class="tier-badge tier-diamond">Level ${lv.level}</span>
      <div style="flex:1; min-width:0;">
        <div style="font-size:12px; font-weight:600; color:var(--text-strong);">Reached during ${esc(lv.gameTitle)}</div>
        <div style="font-size:11px; color:var(--dim);">${formatShortDate(lv.date)}</div>
      </div>
    </div>`).join('') : '<div style="font-size:12px; color:var(--dim);">Level 2 is reached at ' + xpNeededForStep(1, m.baseXp).toLocaleString() + ' XP.</div>';

  return `
    <div class="stats-kpi-grid">
      <div class="stats-kpi"><div class="stats-kpi-lbl">Current Level</div><div class="stats-kpi-val">Level ${m.levelInfo.level}</div><div class="stats-kpi-sub">${m.levelInfo.pct}% to Level ${m.levelInfo.level + 1}</div></div>
      <div class="stats-kpi"><div class="stats-kpi-lbl">Total Lifetime XP</div><div class="stats-kpi-val">${m.totalXp.toLocaleString()} XP</div><div class="stats-kpi-sub">Rate: ${m.xpRate} XP / minute</div></div>
      <div class="stats-kpi"><div class="stats-kpi-lbl">Period XP Earned</div><div class="stats-kpi-val">+${m.periodXp.toLocaleString()} XP</div><div class="stats-kpi-sub">${esc(m.bounds.label)}</div></div>
      <div class="stats-kpi"><div class="stats-kpi-lbl">Next Level Requirement</div><div class="stats-kpi-val">${(m.levelInfo.neededXp - m.levelInfo.currentXp).toLocaleString()} XP</div><div class="stats-kpi-sub">${m.levelInfo.currentXp.toLocaleString()} / ${m.levelInfo.neededXp.toLocaleString()} XP</div></div>
    </div>

    <div class="stats-panel">
      <div class="stats-panel-head">
        <span class="stats-panel-title">Progress to Level ${m.levelInfo.level + 1}</span>
        <span style="font-size:11.5px; color:var(--accent); font-weight:600;">${m.levelInfo.pct}%</span>
      </div>
      <div class="stat-bar-track" style="height:10px;"><div class="stat-bar-fill" style="width:${m.levelInfo.pct}%"></div></div>
      <div style="font-size:12px; color:var(--muted);">
        Progression Formula: Each validated session awards <strong>${m.xpRate} XP per minute</strong>. Stepping from Level L to L+1 requires <strong>round(${m.baseXp} &times; L^1.25) XP</strong> (${xpNeededForStep(1, m.baseXp)} XP for Lv.2, ${xpNeededForStep(5, m.baseXp)} XP for Lv.6, ${xpNeededForStep(10, m.baseXp)} XP for Lv.11). Duplicated or invalid sessions never award XP.
      </div>
    </div>

    <div class="stats-grid-2">
      <div class="stats-panel">
        <span class="stats-panel-title">Recent XP Gains (${esc(m.bounds.label)})</span>
        <div style="display:flex; flex-direction:column; gap:6px; max-height:320px; overflow-y:auto;">${recentGainsHtml}</div>
      </div>
      <div class="stats-panel">
        <span class="stats-panel-title">Level Progression History (Lifetime)</span>
        <div style="display:flex; flex-direction:column; gap:6px; max-height:320px; overflow-y:auto;">${lvlHistHtml}</div>
      </div>
    </div>`;
}

function renderStatsMastery(m) {
  const th = m.thresholds;
  const tiers = [
    ['all', 'All Tiers', m.masteryGames.length],
    ['diamond', `Diamond (${th.diamond}h+)`, m.tierCounts.diamond],
    ['platinum', `Platinum (${th.platinum}–${th.diamond}h)`, m.tierCounts.platinum],
    ['gold', `Gold (${th.gold}–${th.platinum}h)`, m.tierCounts.gold],
    ['silver', `Silver (${th.silver}–${th.gold}h)`, m.tierCounts.silver],
    ['bronze', `Bronze (${th.bronze}–${th.silver}h)`, m.tierCounts.bronze],
    ['unranked', `< ${th.bronze}h`, m.tierCounts.unranked]
  ];

  let list = m.masteryGames.filter(g => {
    if (statsMasteryFilter !== 'all' && g.tier.key !== statsMasteryFilter) return false;
    if (statsMasteryQuery && !g.title.toLowerCase().includes(statsMasteryQuery.toLowerCase())) return false;
    return true;
  });

  if (statsMasterySort === 'playtime_asc') list.sort((a, b) => a.lifetimeSeconds - b.lifetimeSeconds);
  else if (statsMasterySort === 'tier') list.sort((a, b) => b.tier.rank - a.tier.rank || b.lifetimeSeconds - a.lifetimeSeconds);
  else if (statsMasterySort === 'progress') list.sort((a, b) => b.tier.pct - a.tier.pct);
  else if (statsMasterySort === 'name') list.sort((a, b) => a.title.localeCompare(b.title));
  else list.sort((a, b) => b.lifetimeSeconds - a.lifetimeSeconds);

  const cardsHtml = list.length ? list.map(g => {
    const thumb = g.logoUrl || g.iconUrl || '';
    const nextLabel = g.tier.next ? `${g.tier.hours.toFixed(1)}h / ${g.tier.next}h to ${g.tier.nextName}` : `Max Tier (${g.tier.hours.toFixed(1)}h)`;
    return `
      <div class="game-mini-row" style="padding:8px 10px;" onclick="openGameDetails('${g.id}')">
        ${thumb ? `<img class="game-mini-thumb" style="width:48px; height:32px;" src="${esc(thumb)}" />` : `<div class="game-mini-thumb" style="width:48px; height:32px;"></div>`}
        <div style="flex:1; min-width:0;">
          <div style="display:flex; justify-content:space-between; align-items:center; gap:8px;">
            <strong style="font-size:13px; color:var(--text-strong); white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${esc(g.title)}</strong>
            <span class="tier-badge ${g.tier.cls}">${g.tier.name}</span>
          </div>
          <div style="display:flex; align-items:center; gap:8px; margin-top:5px;">
            <div class="stat-bar-track"><div class="stat-bar-fill" style="width:${g.tier.pct}%"></div></div>
            <span style="font-size:11px; color:var(--dim); flex-shrink:0;">${esc(nextLabel)}</span>
          </div>
        </div>
      </div>`;
  }).join('') : '<div style="font-size:12.5px; color:var(--dim);">No games match this tier filter.</div>';

  return `
    <div style="display:flex; gap:6px; flex-wrap:wrap;">
      ${tiers.map(([k, lbl, cnt]) => `<button class="range-pill ${statsMasteryFilter === k ? 'active' : ''}" onclick="statsMasteryFilter='${k}'; renderStatisticsView();">${lbl}: ${cnt}</button>`).join('')}
    </div>

    <div class="stats-panel">
      <div class="stats-panel-head">
        <span class="stats-panel-title">Game Mastery Tiers (Based on Lifetime Playtime)</span>
        <div style="display:flex; gap:6px; flex-wrap:wrap;">
          <input class="range-date-inp" style="width:170px;" placeholder="Filter games..." value="${esc(statsMasteryQuery)}" oninput="statsMasteryQuery=this.value; renderStatisticsView();" />
          <select class="range-date-inp" onchange="statsMasterySort=this.value; renderStatisticsView();">
            <option value="playtime_desc" ${statsMasterySort==='playtime_desc'?'selected':''}>Playtime (High-Low)</option>
            <option value="playtime_asc" ${statsMasterySort==='playtime_asc'?'selected':''}>Playtime (Low-High)</option>
            <option value="tier" ${statsMasterySort==='tier'?'selected':''}>Mastery Tier</option>
            <option value="progress" ${statsMasterySort==='progress'?'selected':''}>Closest to Next Tier</option>
            <option value="name" ${statsMasterySort==='name'?'selected':''}>Name (A-Z)</option>
          </select>
          <button class="btn ghost-sm" style="padding:3px 8px; font-size:11px;" onclick="openSettings('tracking')">Configure Tiers</button>
        </div>
      </div>
      <div style="display:flex; flex-direction:column; gap:6px;">${cardsHtml}</div>
    </div>`;
}

function renderStatsMilestones(m) {
  const recentHtml = m.unlockedMilestones.length ? m.unlockedMilestones.slice(0, 6).map(ms => `
    <div class="ms-card unlocked" ${ms.gameId && m.gameMap[ms.gameId] ? `style="cursor:pointer;" onclick="openGameDetails('${ms.gameId}')"` : ''}>
      <div class="ms-ico">${ms.icon}</div>
      <div style="min-width:0; flex:1;">
        <div style="font-size:12.5px; font-weight:600; color:var(--text-strong);">${esc(ms.title)}</div>
        <div style="font-size:11px; color:var(--muted);">${esc(ms.desc)}</div>
        <div style="font-size:10.5px; color:var(--accent); margin-top:3px;">Unlocked ${formatShortDate(ms.date)}${ms.gameTitle ? ' · ' + esc(ms.gameTitle) : ''}</div>
      </div>
    </div>`).join('') : '<div style="font-size:12px; color:var(--dim);">No milestones unlocked yet.</div>';

  const list = m.milestones.filter(ms => statsMilestoneFilter === 'unlocked' ? ms.unlocked : (statsMilestoneFilter === 'locked' ? !ms.unlocked : true));
  const gridHtml = list.map(ms => `
    <div class="ms-card ${ms.unlocked ? 'unlocked' : 'locked'}" ${ms.gameId && m.gameMap[ms.gameId] ? `style="cursor:pointer;" onclick="openGameDetails('${ms.gameId}')"` : ''}>
      <div class="ms-ico">${ms.unlocked ? ms.icon : '🔒'}</div>
      <div style="min-width:0; flex:1;">
        <div style="display:flex; justify-content:space-between; gap:6px; align-items:center;">
          <strong style="font-size:12.5px; color:var(--text-strong);">${esc(ms.title)}</strong>
          <span style="font-size:10.5px; color:${ms.unlocked ? 'var(--green)' : 'var(--dim)'};">${ms.unlocked ? formatShortDate(ms.date) : esc(ms.progressTxt)}</span>
        </div>
        <div style="font-size:11.5px; color:var(--muted); margin-top:2px;">${esc(ms.desc)}</div>
        ${ms.gameTitle ? `<div style="font-size:10.5px; color:var(--dim); margin-top:2px;">Game: ${esc(ms.gameTitle)}</div>` : ''}
      </div>
    </div>`).join('');

  return `
    <div class="stats-panel">
      <div class="stats-panel-head">
        <span class="stats-panel-title">Recently Achieved Milestones (${m.unlockedMilestones.length} / ${m.milestones.length} Unlocked)</span>
        <div style="display:flex; gap:5px;">
          <button class="range-pill ${statsMilestoneFilter==='all'?'active':''}" onclick="statsMilestoneFilter='all'; renderStatisticsView();">All (${m.milestones.length})</button>
          <button class="range-pill ${statsMilestoneFilter==='unlocked'?'active':''}" onclick="statsMilestoneFilter='unlocked'; renderStatisticsView();">Unlocked (${m.unlockedMilestones.length})</button>
          <button class="range-pill ${statsMilestoneFilter==='locked'?'active':''}" onclick="statsMilestoneFilter='locked'; renderStatisticsView();">In Progress (${m.milestones.length - m.unlockedMilestones.length})</button>
        </div>
      </div>
      <div class="stats-grid-3">${recentHtml}</div>
    </div>

    <div class="stats-panel">
      <span class="stats-panel-title">All Milestones (Based on Recorded Data)</span>
      <div class="stats-grid-2">${gridHtml}</div>
    </div>`;
}

function openSessionDetailModal(sessId) {
  const m = getCachedStatsModel();
  const sess = m.cleanSess.find(s => s.id === sessId);
  const body = document.getElementById('sessionDetailBody');
  if (!sess || !body) return;
  const g = m.gameMap[sess.gameId];
  const stFull = new Date(sess.startTime).toLocaleString();
  const edFull = sess.endTime ? new Date(sess.endTime).toLocaleString() : 'Not recorded';
  const xp = m.xpEnabled ? `${m.sessionXpMap[sess.id] || 0} XP` : 'Disabled';
  body.innerHTML = `
    <div style="font-size:14px; font-weight:700; color:var(--text-strong);">${esc(g ? g.title : 'Unknown Game')}</div>
    <div class="meta-kv-grid">
      <div class="meta-kv-item"><div class="meta-kv-lbl">Duration</div><div class="meta-kv-val">${fmtHumanDur(sess.durationSeconds)} (${fmtHMS(sess.durationSeconds)})</div></div>
      <div class="meta-kv-item"><div class="meta-kv-lbl">Tracking Type</div><div class="meta-kv-val">${esc(sess.sessionType || 'auto')}</div></div>
      <div class="meta-kv-item"><div class="meta-kv-lbl">Start Time</div><div class="meta-kv-val">${esc(stFull)}</div></div>
      <div class="meta-kv-item"><div class="meta-kv-lbl">End Time</div><div class="meta-kv-val">${esc(edFull)}</div></div>
      <div class="meta-kv-item"><div class="meta-kv-lbl">XP Awarded</div><div class="meta-kv-val">${esc(xp)}</div></div>
      <div class="meta-kv-item"><div class="meta-kv-lbl">Session ID</div><div class="meta-kv-val">${esc(sess.id)}</div></div>
    </div>
    ${g ? `<div style="display:flex; justify-content:flex-end; margin-top:4px;"><button class="btn primary" onclick="document.getElementById('sessionDetailBackdrop').style.display='none'; openGameDetails('${g.id}')">Open Game Details</button></div>` : ''}
  `;
  document.getElementById('sessionDetailBackdrop').style.display = 'grid';
}

async function exportSessionsFiltered(format = 'csv') {
  const m = getCachedStatsModel();
  const res = await fetch('/api/export', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      format,
      reportType: 'sessions',
      gameId: statsSessGame === 'all' ? '' : statsSessGame,
      rangeStart: m.bounds.startKey,
      rangeEnd: m.bounds.endKey
    })
  });
  const out = await res.json();
  if (out.ok) showToast(`Exported session history to ${out.path}`);
}

function renderStatsSessions(m) {
  const games = appState.data.games || [];
  let filtered = m.periodSess.filter(sess => {
    if (statsSessGame !== 'all' && sess.gameId !== statsSessGame) return false;
    if (statsSessBucket !== 'all' && getDurationBucket(sess.durationSeconds) !== statsSessBucket) return false;
    if (statsSessQuery) {
      const g = m.gameMap[sess.gameId];
      const title = g ? g.title.toLowerCase() : '';
      if (!title.includes(statsSessQuery.toLowerCase())) return false;
    }
    return true;
  });

  if (statsSessSort === 'date_asc') filtered = [...filtered].sort((a, b) => a.startMs - b.startMs);
  else if (statsSessSort === 'dur_desc') filtered = [...filtered].sort((a, b) => b.durationSeconds - a.durationSeconds);
  else if (statsSessSort === 'dur_asc') filtered = [...filtered].sort((a, b) => a.durationSeconds - b.durationSeconds);

  const fTotal = filtered.reduce((a, x) => a + x.durationSeconds, 0);
  const fAvg = filtered.length ? Math.round(fTotal / filtered.length) : 0;
  const fLong = filtered.reduce((mx, x) => Math.max(mx, x.durationSeconds), 0);
  const activeDaySet = new Set(filtered.map(s => s.dayKey));
  const perDay = activeDaySet.size ? (filtered.length / activeDaySet.size).toFixed(1) : '0.0';

  const pageSize = 50;
  const maxPage = Math.max(1, Math.ceil(filtered.length / pageSize));
  if (statsSessPage > maxPage) statsSessPage = maxPage;
  const slice = filtered.slice((statsSessPage - 1) * pageSize, statsSessPage * pageSize);

  const rowsHtml = slice.length ? slice.map(sess => {
    const g = m.gameMap[sess.gameId];
    const thumb = g ? (g.logoUrl || g.iconUrl || '') : '';
    const stStr = new Date(sess.startTime).toLocaleString(undefined, { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' });
    const edStr = sess.endTime ? new Date(sess.endTime).toLocaleTimeString(undefined, { hour: '2-digit', minute: '2-digit' }) : '—';
    return `
      <div class="sess-row-detail" onclick="openSessionDetailModal('${sess.id}')">
        <div style="display:flex; align-items:center; gap:8px; min-width:0;">
          ${thumb ? `<img class="game-mini-thumb" src="${esc(thumb)}" />` : `<div class="game-mini-thumb"></div>`}
          <span style="font-weight:600; color:var(--text-strong); white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${esc(g ? g.title : 'Unknown Game')}</span>
        </div>
        <span style="color:var(--muted);">${esc(stStr)}</span>
        <span style="color:var(--dim);">${esc(edStr)}</span>
        <span class="status-chip" style="justify-self:start;">${esc(sess.sessionType || 'auto')}</span>
        <span class="session-badge" style="justify-self:end;">${fmtHumanDur(sess.durationSeconds)}</span>
      </div>`;
  }).join('') : '<div style="padding:14px; font-size:12.5px; color:var(--dim);">No recorded sessions match your filters.</div>';

  return `
    <div class="stats-kpi-grid">
      <div class="stats-kpi"><div class="stats-kpi-lbl">Filtered Sessions</div><div class="stats-kpi-val">${filtered.length}</div><div class="stats-kpi-sub">${perDay} sessions / active day</div></div>
      <div class="stats-kpi"><div class="stats-kpi-lbl">Total Playtime</div><div class="stats-kpi-val">${fmtHumanDur(fTotal)}</div><div class="stats-kpi-sub">${activeDaySet.size} active day(s)</div></div>
      <div class="stats-kpi"><div class="stats-kpi-lbl">Average Session</div><div class="stats-kpi-val">${fAvg ? fmtHumanDur(fAvg) : '—'}</div><div class="stats-kpi-sub">Selected filters</div></div>
      <div class="stats-kpi"><div class="stats-kpi-lbl">Longest Session</div><div class="stats-kpi-val">${fLong ? fmtHumanDur(fLong) : '—'}</div><div class="stats-kpi-sub">Single session peak</div></div>
    </div>

    <div class="stats-panel">
      <div class="stats-panel-head">
        <div style="display:flex; gap:6px; flex-wrap:wrap; align-items:center;">
          <input class="range-date-inp" style="width:165px;" placeholder="Search game..." value="${esc(statsSessQuery)}" oninput="statsSessQuery=this.value; statsSessPage=1; renderStatisticsView();" />
          <select class="range-date-inp" onchange="statsSessGame=this.value; statsSessPage=1; renderStatisticsView();">
            <option value="all">All Games</option>
            ${games.map(g => `<option value="${esc(g.id)}" ${statsSessGame===g.id?'selected':''}>${esc(g.title)}</option>`).join('')}
          </select>
          <select class="range-date-inp" onchange="statsSessBucket=this.value; statsSessPage=1; renderStatisticsView();">
            <option value="all" ${statsSessBucket==='all'?'selected':''}>Any Duration</option>
            <option value="lt30" ${statsSessBucket==='lt30'?'selected':''}>&lt; 30 min</option>
            <option value="30_60" ${statsSessBucket==='30_60'?'selected':''}>30m – 1h</option>
            <option value="1_2h" ${statsSessBucket==='1_2h'?'selected':''}>1h – 2h</option>
            <option value="2_4h" ${statsSessBucket==='2_4h'?'selected':''}>2h – 4h</option>
            <option value="4h_plus" ${statsSessBucket==='4h_plus'?'selected':''}>4h+</option>
          </select>
          <select class="range-date-inp" onchange="statsSessSort=this.value; statsSessPage=1; renderStatisticsView();">
            <option value="date_desc" ${statsSessSort==='date_desc'?'selected':''}>Newest First</option>
            <option value="date_asc" ${statsSessSort==='date_asc'?'selected':''}>Oldest First</option>
            <option value="dur_desc" ${statsSessSort==='dur_desc'?'selected':''}>Longest Duration</option>
            <option value="dur_asc" ${statsSessSort==='dur_asc'?'selected':''}>Shortest Duration</option>
          </select>
        </div>
        <div style="display:flex; gap:6px;">
          <button class="btn ghost-sm" onclick="exportSessionsFiltered('csv')">Export CSV</button>
          <button class="btn ghost-sm" onclick="exportSessionsFiltered('json')">Export JSON</button>
        </div>
      </div>

      <div class="sess-row-detail" style="font-size:11px; color:var(--dim); font-weight:700; text-transform:uppercase; cursor:default;">
        <span>Game</span><span>Start</span><span>End</span><span>Source</span><span style="text-align:right;">Duration</span>
      </div>
      <div>${rowsHtml}</div>

      ${maxPage > 1 ? `
        <div style="display:flex; justify-content:space-between; align-items:center; padding-top:6px;">
          <span style="font-size:11.5px; color:var(--dim);">Page ${statsSessPage} of ${maxPage}</span>
          <div style="display:flex; gap:6px;">
            <button class="btn ghost-sm" ${statsSessPage<=1?'disabled':''} onclick="statsSessPage--; renderStatisticsView();">Prev</button>
            <button class="btn ghost-sm" ${statsSessPage>=maxPage?'disabled':''} onclick="statsSessPage++; renderStatisticsView();">Next</button>
          </div>
        </div>` : ''}
    </div>`;
}

async function exportWrappedHtml(year) {
  const res = await fetch('/api/export', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ format: 'html', reportType: 'wrapped', year })
  });
  const out = await res.json();
  if (out.ok) showToast(`Saved ${year} Wrapped report to ${out.path}`);
}

function renderStatsWrapped(m) {
  const curYear = new Date().getFullYear();
  const years = [...new Set([curYear, ...m.cleanSess.map(s => Number(s.dayKey.slice(0, 4)))])].sort((a, b) => b - a);
  if (!years.includes(statsWrappedYear)) statsWrappedYear = years[0] || curYear;

  const ySess = m.cleanSess.filter(s => Number(s.dayKey.slice(0, 4)) === statsWrappedYear);
  const yTotalSec = ySess.reduce((a, s) => a + s.durationSeconds, 0);
  const yDays = new Set(ySess.map(s => s.dayKey));
  const yAvg = ySess.length ? Math.round(yTotalSec / ySess.length) : 0;
  const yLongest = ySess.reduce((mx, s) => Math.max(mx, s.durationSeconds), 0);

  const perGame = {};
  const perMonth = Array(12).fill(0);
  const perWeekday = Array(7).fill(0); // Mon=0..Sun=6
  ySess.forEach(s => {
    perGame[s.gameId] = (perGame[s.gameId] || 0) + s.durationSeconds;
    const d = parseDateKeyLocal(s.dayKey);
    if (d) {
      perMonth[d.getMonth()] += s.durationSeconds;
      perWeekday[(d.getDay() + 6) % 7] += s.durationSeconds;
    }
  });
  const topGames = Object.entries(perGame)
    .map(([gid, sec]) => ({
      gameId: gid,
      title: (m.gameMap[gid] && m.gameMap[gid].title) || 'Unknown Game',
      img: m.gameMap[gid] ? (m.gameMap[gid].logoUrl || m.gameMap[gid].iconUrl || '') : '',
      seconds: sec,
      share: yTotalSec ? Math.round((sec / yTotalSec) * 1000) / 10 : 0
    }))
    .sort((a, b) => b.seconds - a.seconds);

  const monthNames = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  const wdNames = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];
  const maxMonthSec = Math.max(1, ...perMonth);
  const topMonthIdx = yTotalSec ? perMonth.indexOf(Math.max(...perMonth)) : -1;
  const topWdIdx = yTotalSec ? perWeekday.indexOf(Math.max(...perWeekday)) : -1;
  const yMilestones = m.unlockedMilestones.filter(ms => String(ms.date).startsWith(String(statsWrappedYear)));

  const yearActiveAsc = [...yDays].filter(dk => (m.dayStats[dk]?.seconds || 0) >= m.streakMinSec).sort();
  let yLongStreak = 0, run = 0, prev = '';
  yearActiveAsc.forEach(dk => {
    run = (prev && addDaysKey(prev, 1) === dk) ? run + 1 : 1;
    prev = dk;
    if (run > yLongStreak) yLongStreak = run;
  });

  if (!ySess.length) {
    return `
      <div class="stats-panel">
        <div class="stats-panel-head">
          <span class="stats-panel-title">My Wrapped (${statsWrappedYear})</span>
          <select class="range-date-inp" onchange="statsWrappedYear=Number(this.value); renderStatisticsView();">
            ${years.map(y => `<option value="${y}" ${statsWrappedYear===y?'selected':''}>${y}</option>`).join('')}
          </select>
        </div>
        <div style="font-size:13px; color:var(--muted); padding:14px 0;">
          No gaming sessions recorded in <strong>${statsWrappedYear}</strong> yet. Play and track games to generate your ${statsWrappedYear} Wrapped recap from real data.
        </div>
      </div>`;
  }

  const totalSlides = 5;
  if (statsWrappedSlide >= totalSlides) statsWrappedSlide = 0;
  if (statsWrappedSlide < 0) statsWrappedSlide = 0;

  let slideHtml = '';
  if (statsWrappedSlide === 0) {
    slideHtml = `
      <div style="font-size:12px; color:var(--accent); font-weight:700; text-transform:uppercase;">${statsWrappedYear} Headline</div>
      <h3 style="font-size:24px; color:var(--text-strong); margin:0;">${fmtHumanDur(yTotalSec)} played in ${statsWrappedYear}</h3>
      <div class="stats-kpi-grid">
        <div class="stats-kpi"><div class="stats-kpi-lbl">Total Sessions</div><div class="stats-kpi-val">${ySess.length}</div></div>
        <div class="stats-kpi"><div class="stats-kpi-lbl">Games Played</div><div class="stats-kpi-val">${topGames.length}</div></div>
        <div class="stats-kpi"><div class="stats-kpi-lbl">Active Days</div><div class="stats-kpi-val">${yDays.size}</div></div>
        <div class="stats-kpi"><div class="stats-kpi-lbl">Avg Session</div><div class="stats-kpi-val">${fmtHumanDur(yAvg)}</div></div>
      </div>`;
  } else if (statsWrappedSlide === 1) {
    const hero = topGames[0];
    slideHtml = `
      <div style="font-size:12px; color:var(--accent); font-weight:700; text-transform:uppercase;">Top Games of ${statsWrappedYear}</div>
      <div style="font-size:16px; font-weight:700; color:var(--text-strong);">#1 Most Played: ${esc(hero.title)} — ${fmtHumanDur(hero.seconds)} (${hero.share}% of your year)</div>
      <div style="display:flex; flex-direction:column; gap:6px;">
        ${topGames.slice(0, 5).map((tg, idx) => `
          <div class="game-mini-row" onclick="${m.gameMap[tg.gameId] ? `openGameDetails('${tg.gameId}')` : ''}">
            <strong style="min-width:22px; color:var(--accent);">#${idx + 1}</strong>
            ${tg.img ? `<img class="game-mini-thumb" src="${esc(tg.img)}" />` : `<div class="game-mini-thumb"></div>`}
            <div style="flex:1; font-weight:600; color:var(--text-strong);">${esc(tg.title)}</div>
            <div style="font-size:12px; color:var(--muted);">${fmtHumanDur(tg.seconds)} (${tg.share}%)</div>
          </div>`).join('')}
      </div>`;
  } else if (statsWrappedSlide === 2) {
    slideHtml = `
      <div style="font-size:12px; color:var(--accent); font-weight:700; text-transform:uppercase;">Activity Rhythm &amp; Trends</div>
      <div style="display:flex; gap:18px; flex-wrap:wrap; font-size:13px;">
        <div><span style="color:var(--dim);">Most Active Month:</span> <strong style="color:var(--text-strong);">${topMonthIdx >= 0 ? `${monthNames[topMonthIdx]} (${fmtHumanDur(perMonth[topMonthIdx])})` : '—'}</strong></div>
        <div><span style="color:var(--dim);">Favorite Day:</span> <strong style="color:var(--text-strong);">${topWdIdx >= 0 ? `${wdNames[topWdIdx]} (${fmtHumanDur(perWeekday[topWdIdx])})` : '—'}</strong></div>
      </div>
      <div class="act-chart" style="height:120px;">
        ${perMonth.map((sec, idx) => `<div class="act-col" title="${monthNames[idx]}: ${fmtHumanDur(sec)}"><div class="act-bar" style="height:${sec > 0 ? Math.max(4, Math.round((sec / maxMonthSec) * 100)) : 0}%;"></div></div>`).join('')}
      </div>
      <div class="act-labels">${monthNames.map(mn => `<span>${mn}</span>`).join('')}</div>`;
  } else if (statsWrappedSlide === 3) {
    slideHtml = `
      <div style="font-size:12px; color:var(--accent); font-weight:700; text-transform:uppercase;">Streaks &amp; Milestones in ${statsWrappedYear}</div>
      <div style="display:flex; gap:18px; flex-wrap:wrap; font-size:13px;">
        <div><span style="color:var(--dim);">Longest Streak in ${statsWrappedYear}:</span> <strong>${yLongStreak} day(s)</strong></div>
        <div><span style="color:var(--dim);">Longest Single Session:</span> <strong>${fmtHumanDur(yLongest)}</strong></div>
        <div><span style="color:var(--dim);">Milestones Reached:</span> <strong>${yMilestones.length}</strong></div>
      </div>
      <div style="display:flex; flex-direction:column; gap:6px; max-height:190px; overflow-y:auto;">
        ${yMilestones.length ? yMilestones.slice(0, 6).map(ms => `<div class="ms-card unlocked" style="padding:6px 9px;"><div class="ms-ico" style="width:24px;height:24px;font-size:12px;">${ms.icon}</div><div><strong>${esc(ms.title)}</strong><div style="font-size:11px;color:var(--dim);">${formatShortDate(ms.date)}</div></div></div>`).join('') : '<div style="font-size:12px;color:var(--dim);">No milestones unlocked in this year yet.</div>'}
      </div>`;
  } else {
    slideHtml = `
      <div style="font-size:12px; color:var(--accent); font-weight:700; text-transform:uppercase;">${statsWrappedYear} Recap Poster</div>
      <h3 style="font-size:20px; color:var(--text-strong); margin:0;">Your Year on ChronoPlay</h3>
      <div class="meta-kv-grid">
        <div class="meta-kv-item"><div class="meta-kv-lbl">Total Playtime</div><div class="meta-kv-val">${fmtHumanDur(yTotalSec)}</div></div>
        <div class="meta-kv-item"><div class="meta-kv-lbl">Top Game</div><div class="meta-kv-val">${esc(topGames[0]?.title || '—')}</div></div>
        <div class="meta-kv-item"><div class="meta-kv-lbl">Most Active Month</div><div class="meta-kv-val">${topMonthIdx >= 0 ? monthNames[topMonthIdx] : '—'}</div></div>
        <div class="meta-kv-item"><div class="meta-kv-lbl">Most Active Day</div><div class="meta-kv-val">${topWdIdx >= 0 ? wdNames[topWdIdx] : '—'}</div></div>
        <div class="meta-kv-item"><div class="meta-kv-lbl">Longest Streak</div><div class="meta-kv-val">${yLongStreak} day(s)</div></div>
        <div class="meta-kv-item"><div class="meta-kv-lbl">Sessions Logged</div><div class="meta-kv-val">${ySess.length}</div></div>
      </div>
      <div><button class="btn primary" onclick="exportWrappedHtml(${statsWrappedYear})">Export ${statsWrappedYear} Wrapped Report (HTML)</button></div>`;
  }

  return `
    <div class="stats-panel">
      <div class="stats-panel-head">
        <div style="display:flex; align-items:center; gap:8px;">
          <span class="stats-panel-title">My Wrapped Annual Recap</span>
          <select class="range-date-inp" onchange="statsWrappedYear=Number(this.value); statsWrappedSlide=0; renderStatisticsView();">
            ${years.map(y => `<option value="${y}" ${statsWrappedYear===y?'selected':''}>${y}</option>`).join('')}
          </select>
        </div>
        <button class="btn ghost-sm" onclick="exportWrappedHtml(${statsWrappedYear})">Export Wrapped HTML</button>
      </div>
      <div class="wrapped-stage">${slideHtml}</div>
      <div style="display:flex; justify-content:space-between; align-items:center;">
        <button class="btn ghost-sm" ${statsWrappedSlide<=0?'disabled':''} onclick="statsWrappedSlide--; renderStatisticsView();">&larr; Previous</button>
        <div style="display:flex; gap:5px;">
          ${[0,1,2,3,4].map(i => `<button class="range-pill ${statsWrappedSlide===i?'active':''}" onclick="statsWrappedSlide=${i}; renderStatisticsView();">${i+1}</button>`).join('')}
        </div>
        <button class="btn primary" style="padding:5px 12px; font-size:12px;" ${statsWrappedSlide>=4?'disabled':''} onclick="statsWrappedSlide++; renderStatisticsView();">Next &rarr;</button>
      </div>
    </div>`;
}

async function saveMasteryThresholds() {
  const b = Number(document.getElementById('inpTierBronze').value || 1);
  const s = Number(document.getElementById('inpTierSilver').value || 10);
  const g = Number(document.getElementById('inpTierGold').value || 25);
  const p = Number(document.getElementById('inpTierPlatinum').value || 50);
  const d = Number(document.getElementById('inpTierDiamond').value || 100);
  await updateSetting('masteryThresholds', { bronze: b, silver: s, gold: g, platinum: p, diamond: d });
  showToast('Saved Mastery Tier thresholds!');
}

async function resetMasteryThresholds() {
  await updateSetting('masteryThresholds', { bronze: 1, silver: 10, gold: 25, platinum: 50, diamond: 100 });
  showToast('Reset Mastery Tiers to defaults.');
}

function bulkRemove() {
  const count = selectedIds.size;
  if (!count) return;
  if (!getSettings().confirmRemove) {
    bulkAction('remove');
    return;
  }
  openConfirmModal(
    `Remove ${count} Selected Game${count === 1 ? '' : 's'}`,
    `Remove ${count} selected game(s) from ChronoPlay? This deletes their library entries, sessions, and Config Vault snapshots.`,
    'Your actual game installation files on disk will not be affected.',
    'Remove All Selected',
    () => bulkAction('remove')
  );
}

// Right-Click Game Context Menu
function openGameMenu(evt, gameId) {
  evt.preventDefault();
  evt.stopPropagation();
  closePopovers();
  const g = (appState.data.games || []).find(x => x.id === gameId);
  if (!g) return;
  ctxTargetGameId = gameId;
  const isPinned = (appState.data.quickLaunch || []).includes(gameId);
  const inPlayNext = (appState.data.playNext || []).includes(gameId);
  const menu = document.getElementById('gameContextMenu');
  menu.innerHTML = `
    <div style="padding:4px 10px 6px; font-size:11px; font-weight:700; color:var(--dim); border-bottom:1px solid var(--border-glass); margin-bottom:4px; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${esc(g.title)}</div>
    <button class="ctx-item" onclick="closeGameMenu(); ${g.launchPath && !g.exeMissing ? `launchGame('${g.id}')` : `locateGame('${g.id}')`}">
      <span>&#9654;</span><span>${g.launchPath && !g.exeMissing ? 'Play' : 'Locate .EXE'}</span>
    </button>
    ${g.launchPath ? `<button class="ctx-item" onclick="closeGameMenu(); openGameFolder('${g.id}')"><span>&#128193;</span><span>Open game folder</span></button>` : ''}
    <button class="ctx-item" onclick="closeGameMenu(); editGame('${g.id}')"><span>&#9998;</span><span>Edit game</span></button>
    <button class="ctx-item" onclick="closeGameMenu(); pinQuickLaunch('${g.id}', 'toggle')">
      <span>&#128204;</span><span>${isPinned ? 'Remove from Quick Launch' : 'Add to Quick Launch'}</span>
    </button>
    <button class="ctx-item" onclick="closeGameMenu(); togglePlayNext('${g.id}', 'toggle')">
      <span>&#9776;</span><span>${inPlayNext ? 'Remove from Play Next' : 'Add to Play Next'}</span>
    </button>
    <button class="ctx-item" onclick="closeGameMenu(); setHomeFeaturedGame('${g.id}')">
      <span>&#9733;</span><span>Feature on Home</span>
    </button>
    <button class="ctx-item" onclick="closeGameMenu(); openGameDetails('${g.id}', 'detSessions')"><span>&#128337;</span><span>View play history</span></button>
    <div class="ctx-sep"></div>
    <button class="ctx-item danger" onclick="closeGameMenu(); askDeleteGame('${g.id}')"><span>&#128465;</span><span>Remove from library</span></button>
  `;
  const x = Math.min(evt.clientX, window.innerWidth - 228);
  const y = Math.min(evt.clientY, window.innerHeight - 250);
  menu.style.left = Math.max(8, x) + 'px';
  menu.style.top = Math.max(8, y) + 'px';
  menu.classList.add('open');
}

function closeGameMenu() {
  ctxTargetGameId = null;
  const menu = document.getElementById('gameContextMenu');
  if (menu) menu.classList.remove('open');
}

// Drag & Drop .EXE visual overlay (pywebview DOMEventHandler adds files via on_dom_drop)
let dropHideTimer = null;
document.addEventListener('dragover', (e) => {
  if (e.dataTransfer && [...(e.dataTransfer.types || [])].includes('Files')) {
    e.preventDefault();
    clearTimeout(dropHideTimer);
    document.getElementById('dropOverlay').classList.add('open');
    dropHideTimer = setTimeout(() => {
      document.getElementById('dropOverlay').classList.remove('open');
    }, 300);
  }
});
document.addEventListener('drop', (e) => {
  e.preventDefault();
  clearTimeout(dropHideTimer);
  document.getElementById('dropOverlay').classList.remove('open');
});

/* ==========================================
 * V2.6 EXPANSION: MODULAR FEATURE CONTROLLERS
 * ========================================== */
function fmtDiskSize(bytes) {
  const b = Number(bytes || 0);
  if (!b || b <= 0) return '0 B';
  if (b >= 1099511627776) return (b / 1099511627776).toFixed(2) + ' TB';
  if (b >= 1073741824) return (b / 1073741824).toFixed(2) + ' GB';
  if (b >= 1048576) return (b / 1048576).toFixed(1) + ' MB';
  return Math.round(b / 1024) + ' KB';
}

/* 1. GAME UPDATE TRACKING */
async function checkLibraryUpdates(force = true, gameId = '') {
  showToast(gameId ? 'Checking game update status...' : 'Checking library updates...');
  try {
    const res = await fetch('/api/check-updates', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ force: Boolean(force), gameId })
    });
    const out = await res.json();
    await refresh(true);
    if (selectedGameId) renderDetailsView();
    if (out.ok) {
      const n = Number(out.updatesFound || 0);
      showToast(n ? `${n} game update(s) detected.` : 'Update check complete — no unexcluded updates found.');
    }
  } catch (e) {
    showToast('Update check failed.');
  }
}

async function toggleExcludeUpdates(gameId) {
  const g = (appState.data.games || []).find(x => x.id === gameId);
  if (!g) return;
  await fetch('/api/exclude-updates', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ gameId, exclude: !g.excludeUpdates })
  });
  await refresh(true);
  if (selectedGameId) renderDetailsView();
}

/* 2. SMART COLLECTIONS */
const SMART_RULE_FIELDS = [
  { id: 'genre', label: 'Genre contains', type: 'text', ph: 'e.g., RPG' },
  { id: 'tags', label: 'Tag contains', type: 'text', ph: 'e.g., Co-op' },
  { id: 'title', label: 'Title contains', type: 'text', ph: 'e.g., Elder' },
  { id: 'launcher', label: 'Launcher / Platform', type: 'select', opts: ['Steam', 'Epic', 'GOG', 'Xbox', 'Manual'] },
  { id: 'status', label: 'Completion Status', type: 'select', opts: ['Backlog', 'Playing', 'On Hold', 'Completed', 'Dropped', 'Unset'] },
  { id: 'installed', label: 'Installed Status', type: 'select', opts: ['true', 'false'] },
  { id: 'favorite', label: 'Favorited', type: 'select', opts: ['true', 'false'] },
  { id: 'backlog', label: 'In Play Next Queue', type: 'select', opts: ['true', 'false'] },
  { id: 'playtime_gt', label: 'Playtime >= (hours)', type: 'number', ph: '10' },
  { id: 'playtime_lt', label: 'Playtime <= (hours)', type: 'number', ph: '1' },
  { id: 'last_played_days_lt', label: 'Played within (days)', type: 'number', ph: '14' },
  { id: 'last_played_days_gt', label: 'Unplayed for >= (days)', type: 'number', ph: '30' },
  { id: 'added_days_lt', label: 'Added within (days)', type: 'number', ph: '30' },
  { id: 'rating_gt', label: 'IGDB Rating >=', type: 'number', ph: '80' },
  { id: 'ach_pct_gt', label: 'Achievements >= (%)', type: 'number', ph: '50' },
];

function evalSmartRule(g, rule, data) {
  const f = rule.field;
  const v = String(rule.value ?? '').trim();
  const vl = v.toLowerCase();
  const hrs = (g.liveTotal !== undefined ? g.liveTotal : (g.totalSeconds || 0)) / 3600;
  const now = Date.now();
  const lpTs = g.lastPlayedTs || (g.lastPlayed ? (new Date(g.lastPlayed).getTime() || 0) : 0);
  const addTs = g.addedAt ? (new Date(g.addedAt).getTime() || 0) : 0;
  const achs = g.achievements || [];
  const achPct = achs.length ? (achs.filter(a => a.unlocked).length / achs.length) * 100 : 0;
  const isInst = Boolean(g.launchPath && !g.exeMissing);
  const isFav = (g.collections || []).includes('Favorites');
  const isPn = ((data && data.playNext) || []).includes(g.id);
  const meta = g.metadata || {};
  const lpLower = String(g.launchPath || '').toLowerCase();
  const inferredLauncher = lpLower.startsWith('steam://') || lpLower.includes('steamapps') ? 'Steam'
    : (lpLower.startsWith('com.epicgames.launcher://') ? 'Epic'
    : (lpLower.includes('xboxgames') ? 'Xbox' : (lpLower.includes('gog') ? 'GOG' : 'Manual')));

  if (f === 'genre') return (g.genre || '').toLowerCase().includes(vl);
  if (f === 'tags') return (g.tags || []).some(t => t.toLowerCase().includes(vl));
  if (f === 'title') return (g.title || '').toLowerCase().includes(vl);
  if (f === 'launcher') return inferredLauncher.toLowerCase() === vl || (meta.platforms || []).some(p => p.toLowerCase().includes(vl));
  if (f === 'status') return String(g.status || 'Unset').toLowerCase() === vl;
  if (f === 'installed') return String(isInst) === vl;
  if (f === 'favorite') return String(isFav) === vl;
  if (f === 'backlog') return String(isPn) === vl;
  if (f === 'playtime_gt') return hrs >= (parseFloat(v) || 0);
  if (f === 'playtime_lt') return hrs <= (parseFloat(v) || 0);
  if (f === 'last_played_days_lt') return lpTs > 0 && ((now - lpTs) / 86400000) <= (parseFloat(v) || 0);
  if (f === 'last_played_days_gt') return lpTs === 0 || ((now - lpTs) / 86400000) >= (parseFloat(v) || 0);
  if (f === 'added_days_lt') return addTs > 0 && ((now - addTs) / 86400000) <= (parseFloat(v) || 0);
  if (f === 'rating_gt') return Number(meta.rating || 0) >= (parseFloat(v) || 0);
  if (f === 'ach_pct_gt') return achs.length > 0 && achPct >= (parseFloat(v) || 0);
  return true;
}

function evalSmartCollection(g, sc, data) {
  const rules = sc.rules || [];
  if (!rules.length) return false;
  if ((sc.logic || 'AND') === 'OR') return rules.some(r => evalSmartRule(g, r, data));
  return rules.every(r => evalSmartRule(g, r, data));
}

function renderSmartCollectionsNav(allGames, libActive) {
  const wrap = document.getElementById('smartCollectionNav');
  if (!wrap) return;
  const smartCols = appState.data.smartCollections || [];
  if (!smartCols.length) {
    wrap.innerHTML = '<div style="font-size:11px; color:var(--dim); padding:4px 8px;">No smart collections yet</div>';
    return;
  }
  wrap.innerHTML = smartCols.map(sc => {
    const cnt = allGames.filter(g => evalSmartCollection(g, sc, appState.data)).length;
    const key = `SMART:${sc.id}`;
    return `<button class="nav-btn ${(libActive && selectedCollection === key) ? 'active' : ''}" onclick="selectCollection('${key}')">
      <span class="nav-left-inner" style="min-width:0;"><span>${esc(sc.icon || '⚡')}</span><span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">${esc(sc.name)}</span></span>
      <span class="nav-right">
        <span class="nav-del" title="Edit Smart Collection" onclick="event.stopPropagation(); openSmartCollectionModal('${sc.id}')">&#9998;</span>
        <span class="badge-count">${cnt}</span>
      </span>
    </button>`;
  }).join('');
}

let editingSmartColId = null;
let editingSmartRules = [];

function openSmartCollectionModal(scId = null) {
  editingSmartColId = scId;
  const existing = (appState.data.smartCollections || []).find(x => x.id === scId);
  document.getElementById('smartColModalTitle').textContent = existing ? 'Edit Smart Collection' : 'New Smart Collection';
  document.getElementById('smartColName').value = existing ? existing.name : '';
  document.getElementById('smartColLogic').value = existing ? (existing.logic || 'AND') : 'AND';
  document.getElementById('smartColIcon').value = existing ? (existing.icon || '⚡') : '⚡';
  document.getElementById('btnDeleteSmartCol').style.display = existing ? 'inline-flex' : 'none';
  editingSmartRules = existing ? JSON.parse(JSON.stringify(existing.rules || [])) : [{ field: 'installed', op: 'is', value: 'true' }];
  renderSmartRulesEditor();
  updateSmartColPreview();
  document.getElementById('smartColBackdrop').style.display = 'grid';
}

function closeSmartCollectionModal() {
  document.getElementById('smartColBackdrop').style.display = 'none';
}

function addSmartRuleRow() {
  editingSmartRules.push({ field: 'genre', op: 'contains', value: '' });
  renderSmartRulesEditor();
  updateSmartColPreview();
}

function removeSmartRuleRow(idx) {
  editingSmartRules.splice(idx, 1);
  renderSmartRulesEditor();
  updateSmartColPreview();
}

function renderSmartRulesEditor() {
  const list = document.getElementById('smartRulesList');
  if (!list) return;
  list.innerHTML = editingSmartRules.map((r, idx) => {
    const fDef = SMART_RULE_FIELDS.find(x => x.id === r.field) || SMART_RULE_FIELDS[0];
    const fieldOpts = SMART_RULE_FIELDS.map(fd => `<option value="${fd.id}" ${fd.id === r.field ? 'selected' : ''}>${fd.label}</option>`).join('');
    const valHtml = fDef.type === 'select'
      ? `<select class="select-input" onchange="editingSmartRules[${idx}].value=this.value; updateSmartColPreview()">${fDef.opts.map(o => `<option value="${o}" ${String(r.value) === o ? 'selected' : ''}>${o}</option>`).join('')}</select>`
      : `<input type="${fDef.type}" value="${esc(r.value || '')}" placeholder="${esc(fDef.ph || '')}" oninput="editingSmartRules[${idx}].value=this.value; updateSmartColPreview()" />`;
    return `<div class="smart-rule-row">
      <select class="select-input" style="grid-column:span 2;" onchange="editingSmartRules[${idx}].field=this.value; renderSmartRulesEditor(); updateSmartColPreview()">${fieldOpts}</select>
      ${valHtml}
      <button class="btn ghost-sm" onclick="removeSmartRuleRow(${idx})" title="Remove rule">&#10005;</button>
    </div>`;
  }).join('');
}

function updateSmartColPreview() {
  const sc = { logic: document.getElementById('smartColLogic').value, rules: editingSmartRules };
  const cnt = getEnrichedLibraryGames().filter(g => evalSmartCollection(g, sc, appState.data)).length;
  const el = document.getElementById('smartColPreviewCount');
  if (el) el.textContent = `Live Preview: ${cnt} matching game(s)`;
}

async function saveSmartCollection() {
  const name = document.getElementById('smartColName').value.trim();
  if (!name) { showToast('Please enter a collection name.'); return; }
  const res = await fetch('/api/smart-collections', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      action: 'save',
      collection: {
        id: editingSmartColId || undefined,
        name,
        icon: document.getElementById('smartColIcon').value.trim() || '⚡',
        logic: document.getElementById('smartColLogic').value || 'AND',
        rules: editingSmartRules.filter(r => String(r.value || '').trim() !== '')
      }
    })
  });
  const out = await res.json();
  closeSmartCollectionModal();
  await refresh(true);
  if (out.ok && out.collection) selectCollection(`SMART:${out.collection.id}`);
  showToast('Smart collection saved!');
}

async function deleteCurrentSmartCollection() {
  if (!editingSmartColId) return;
  await fetch('/api/smart-collections', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ action: 'delete', id: editingSmartColId })
  });
  if (selectedCollection === `SMART:${editingSmartColId}`) selectedCollection = 'ALL';
  closeSmartCollectionModal();
  await refresh(true);
  showToast('Smart collection deleted.');
}

/* 3. STORAGE MANAGEMENT VIEW */
let storageSortMode = 'size_desc';
let storageFilterText = '';
let storageOnlyIssues = false;

function openStorage() {
  lastMainView = 'storage';
  selectedGameId = null;
  hideAllMainViews();
  document.getElementById('storageView').classList.add('open');
  renderFromCache();
  renderStorageView();
  if (!appState.data.storageScanCache) triggerStorageScan(false);
}

async function triggerStorageScan(showNotify = true) {
  if (showNotify) showToast('Scanning game installation directories...');
  await fetch('/api/storage-scan', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' });
  await refresh(true);
  renderStorageView();
  if (showNotify) showToast('Storage scan updated.');
}

async function setGameInstallDir(gameId) {
  const res = await fetch('/api/set-install-dir', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ gameId })
  });
  const out = await res.json();
  if (out.ok) {
    await refresh(true);
    if (selectedGameId) renderDetailsView();
    if (document.getElementById('storageView').classList.contains('open')) renderStorageView();
    showToast('Install folder updated.');
  }
}

function renderStorageView() {
  const sv = document.getElementById('storageView');
  if (!sv) return;
  const cache = appState.data.storageScanCache || { totalBytes: 0, drives: [], games: {}, duplicateDirs: {}, scannedAt: '' };
  const rawGamesMap = (cache.games && typeof cache.games === 'object') ? cache.games : {};
  const dupLookup = {};
  Object.entries(cache.duplicateDirs || {}).forEach(([dirKey, ids]) => {
    if (Array.isArray(ids) && ids.length > 1) ids.forEach(gid => { dupLookup[gid] = true; });
  });
  const allEntries = (appState.data.games || []).map(g => {
    const row = rawGamesMap[g.id] || {};
    const inst = row.installDir !== undefined ? row.installDir : (g.installDir || '');
    const sb = row.sizeBytes !== undefined ? row.sizeBytes : (g.storageBytes || 0);
    return {
      gameId: g.id,
      title: g.title,
      installDir: inst,
      drive: row.drive || (inst ? inst.slice(0, 2).toUpperCase() : ''),
      sizeBytes: Number(sb || 0),
      missing: Boolean(row.missing || g.exeMissing),
      duplicateDir: Boolean(dupLookup[g.id])
    };
  });
  let entries = [...allEntries];
  if (storageFilterText.trim()) {
    const q = storageFilterText.trim().toLowerCase();
    entries = entries.filter(e => `${e.title} ${e.installDir} ${e.drive}`.toLowerCase().includes(q));
  }
  if (storageOnlyIssues) entries = entries.filter(e => e.missing || e.duplicateDir);
  if (storageSortMode === 'size_desc') entries.sort((a, b) => (b.sizeBytes || 0) - (a.sizeBytes || 0));
  else if (storageSortMode === 'size_asc') entries.sort((a, b) => (a.sizeBytes || 0) - (b.sizeBytes || 0));
  else entries.sort((a, b) => a.title.localeCompare(b.title));

  const missingCnt = allEntries.filter(e => e.missing).length;
  const dupCnt = allEntries.filter(e => e.duplicateDir).length;
  const largest = [...allEntries].sort((a, b) => (b.sizeBytes || 0) - (a.sizeBytes || 0))[0];

  sv.innerHTML = `
    <div class="details-topbar">
      <button class="btn ghost-sm" onclick="openHome()">&larr; Home</button>
      <h2 style="font-size:16px; color:var(--text-strong); margin:0;">Storage Management</h2>
      <button class="btn primary" onclick="triggerStorageScan(true)">Scan Disk Usage</button>
    </div>

    <section class="details-stats-bar">
      <div class="d-stat-box"><div class="d-stat-lbl">Total Game Storage</div><div class="d-stat-val">${fmtDiskSize(cache.totalBytes)}</div></div>
      <div class="d-stat-box"><div class="d-stat-lbl">Tracked Folders</div><div class="d-stat-val">${allEntries.filter(e => e.installDir).length}</div></div>
      <div class="d-stat-box"><div class="d-stat-lbl">Largest Game</div><div class="d-stat-val" style="font-size:13.5px;">${largest && largest.sizeBytes > 0 ? `${esc(largest.title)} (${fmtDiskSize(largest.sizeBytes)})` : '—'}</div></div>
      <div class="d-stat-box"><div class="d-stat-lbl">Folder Alerts</div><div class="d-stat-val">${missingCnt} Missing · ${dupCnt} Shared</div></div>
    </section>

    <div class="storage-drives-grid">
      ${(cache.drives || []).length ? (cache.drives || []).map(d => {
        const gBytes = Number(d.gamesBytes || 0);
        const totBytes = Number(d.totalBytes || 0);
        const freeBytes = Number(d.freeBytes || 0);
        const usedBytes = Math.max(0, totBytes - freeBytes);
        const gPct = totBytes > 0 ? Math.min(100, Math.round((gBytes / totBytes) * 1000) / 10) : 0;
        const usedPct = totBytes > 0 ? Math.min(100, Math.round((Math.max(0, usedBytes - gBytes) / totBytes) * 1000) / 10) : 0;
        const gCnt = allEntries.filter(e => e.drive === d.drive).length;
        return `<div class="storage-drive-card">
          <div style="display:flex; justify-content:space-between; align-items:center;">
            <strong style="color:var(--text-strong);">Drive ${esc(d.drive)}</strong>
            <span style="font-size:11.5px; color:var(--accent); font-weight:600;">${fmtDiskSize(gBytes)} in games (${gCnt})</span>
          </div>
          <div class="storage-bar-track">
            <div class="storage-bar-games" style="width:${gPct}%;"></div>
            <div class="storage-bar-other" style="width:${Math.max(0, usedPct)}%;"></div>
          </div>
          <div style="display:flex; justify-content:space-between; font-size:11px; color:var(--dim);">
            <span>Free: ${fmtDiskSize(freeBytes)}</span>
            <span>Total: ${fmtDiskSize(totBytes)}</span>
          </div>
        </div>`;
      }).join('') : '<div style="font-size:12.5px; color:var(--dim);">Click <strong>Scan Disk Usage</strong> to measure attached drives and tracked game folders.</div>'}
    </div>

    <div style="display:flex; gap:8px; flex-wrap:wrap; align-items:center;">
      <input id="storageFilterInput" class="search-input" style="max-width:260px; background:var(--input-bg); border:1px solid var(--border-glass); border-radius:8px; padding:6px 10px;" value="${esc(storageFilterText)}" placeholder="Filter games or folders..." oninput="storageFilterText=this.value; renderStorageView()" />
      <select class="select-input" style="width:165px;" onchange="storageSortMode=this.value; renderStorageView()">
        <option value="size_desc" ${storageSortMode === 'size_desc' ? 'selected' : ''}>Largest First</option>
        <option value="size_asc" ${storageSortMode === 'size_asc' ? 'selected' : ''}>Smallest First</option>
        <option value="alpha" ${storageSortMode === 'alpha' ? 'selected' : ''}>Title (A-Z)</option>
      </select>
      <button class="btn ghost-sm ${storageOnlyIssues ? 'active' : ''}" onclick="storageOnlyIssues=!storageOnlyIssues; renderStorageView()">Issues Only (${missingCnt + dupCnt})</button>
      <span style="font-size:11px; color:var(--dim); margin-left:auto;">${cache.scannedAt ? `Last scan: ${esc(cache.scannedAt)}` : ''}</span>
    </div>

    <div class="storage-table">
      ${entries.length ? entries.map(e => `
        <div class="storage-row">
          <div style="min-width:0; cursor:pointer;" onclick="openGameDetails('${e.gameId}')">
            <strong style="color:var(--text-strong); display:block; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${esc(e.title)}</strong>
            <span style="font-size:11px; color:${e.missing ? 'var(--red)' : (e.duplicateDir ? '#fbbf24' : 'var(--dim)')};">
              ${e.missing ? 'Missing executable/folder' : (e.duplicateDir ? 'Shared directory detected' : `Drive ${esc(e.drive || 'N/A')}`)}
            </span>
          </div>
          <div style="font-size:11.5px; color:var(--muted); overflow:hidden; text-overflow:ellipsis; white-space:nowrap;" title="${esc(e.installDir || 'Not mapped')}">${esc(e.installDir || 'Not mapped')}</div>
          <div style="font-weight:700; color:var(--text-strong); text-align:right;">${e.sizeBytes > 0 ? fmtDiskSize(e.sizeBytes) : '—'}</div>
          <div style="display:flex; gap:5px; justify-content:flex-end;">
            <button class="btn ghost-sm" onclick="setGameInstallDir('${e.gameId}')">Browse</button>
            ${e.installDir ? `<button class="btn ghost-sm" onclick="openGameFolder('${e.gameId}')">Open</button>` : ''}
          </div>
        </div>`).join('') : '<span style="font-size:12.5px; color:var(--dim);">No matching library storage records.</span>'}
    </div>
  `;
}

/* 4. GAME HISTORY SUB-VIEW INSIDE TIMELINE */
let histSearchText = '';
let histEventFilter = 'all';
let histGameFilter = 'all';
let histSelectedIds = new Set();

function renderHistoryTabHtml(gameMap) {
  const raw = appState.data.history || [];
  const filtered = raw.filter(h => {
    if (histEventFilter !== 'all' && h.type !== histEventFilter) return false;
    if (histGameFilter !== 'all' && h.gameId !== histGameFilter) return false;
    if (histSearchText.trim()) {
      const q = histSearchText.trim().toLowerCase();
      if (!`${h.gameTitle || ''} ${h.details || ''} ${h.type || ''}`.toLowerCase().includes(q)) return false;
    }
    return true;
  });
  const types = [...new Set(raw.map(x => x.type).filter(Boolean))];
  const gamesOpts = (appState.data.games || []).map(g => `<option value="${g.id}" ${histGameFilter === g.id ? 'selected' : ''}>${esc(g.title)}</option>`).join('');

  return `
    <div style="display:flex; gap:8px; flex-wrap:wrap; align-items:center;">
      <input class="search-input" style="max-width:240px; background:var(--input-bg); border:1px solid var(--border-glass); border-radius:8px; padding:6px 10px;" value="${esc(histSearchText)}" placeholder="Search event history..." oninput="histSearchText=this.value; renderTimelineView()" />
      <select class="select-input" style="width:155px;" onchange="histEventFilter=this.value; renderTimelineView()">
        <option value="all">All Event Types</option>
        ${types.map(t => `<option value="${esc(t)}" ${histEventFilter === t ? 'selected' : ''}>${esc(t.replace(/_/g, ' '))}</option>`).join('')}
      </select>
      <select class="select-input" style="width:165px;" onchange="histGameFilter=this.value; renderTimelineView()">
        <option value="all">All Games</option>
        ${gamesOpts}
      </select>
      <button class="btn ghost-sm" onclick="exportHistoryFile('csv')">Export CSV</button>
      <button class="btn ghost-sm" onclick="exportHistoryFile('json')">Export JSON</button>
      ${histSelectedIds.size ? `<button class="btn danger" style="padding:4px 10px; font-size:11.5px;" onclick="clearHistoryEvents(false)">Delete Selected (${histSelectedIds.size})</button>` : ''}
      ${raw.length ? `<button class="btn danger" style="padding:4px 10px; font-size:11.5px; margin-left:auto;" onclick="clearHistoryEvents(true)">Clear All</button>` : ''}
    </div>
    <div style="display:flex; flex-direction:column; gap:6px;">
      ${filtered.length ? filtered.slice(0, 200).map(ev => {
        const checked = histSelectedIds.has(ev.id) ? 'checked' : '';
        const dt = ev.timestamp ? new Date(ev.timestamp).toLocaleString() : '';
        const g = gameMap[ev.gameId];
        return `<div class="storage-row" style="grid-template-columns: 24px 120px 1fr auto;">
          <input type="checkbox" ${checked} onchange="if(this.checked)histSelectedIds.add('${ev.id}');else histSelectedIds.delete('${ev.id}'); renderTimelineView()" />
          <span class="tag-pill" style="justify-self:start; font-size:10.5px;">${esc((ev.type || 'event').replace(/_/g, ' '))}</span>
          <div style="min-width:0; cursor:${g ? 'pointer' : 'default'};" onclick="${g ? `openGameDetails('${g.id}')` : ''}">
            <strong style="color:var(--text-strong);">${esc(ev.gameTitle || 'ChronoPlay')}</strong>
            <span style="font-size:11.5px; color:var(--muted); margin-left:6px;">${esc(ev.details || '')}</span>
          </div>
          <span style="font-size:11px; color:var(--dim);">${esc(dt)}</span>
        </div>`;
      }).join('') : '<span style="font-size:12.5px; color:var(--dim);">No history events recorded for these filters yet.</span>'}
    </div>
  `;
}

function clearHistoryEvents(clearAll) {
  openConfirmModal(
    clearAll ? 'Clear All Game History' : 'Delete Selected History Events',
    clearAll ? 'Remove every recorded chronological event log entry?' : `Delete ${histSelectedIds.size} selected history event(s)?`,
    'Playtime totals and game library entries are not affected.',
    'Confirm Delete',
    async () => {
      await fetch('/api/history-clear', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(clearAll ? { all: true } : { eventIds: [...histSelectedIds] })
      });
      histSelectedIds.clear();
      await refresh(true);
      renderTimelineView();
      showToast('History updated.');
    }
  );
}

async function exportHistoryFile(fmt) {
  const res = await fetch('/api/history-export', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ format: fmt })
  });
  const out = await res.json();
  if (out.ok && out.path) showToast(`Exported history to ${out.path}`);
  else if (!out.cancelled) showToast('History export failed.');
}

/* 5. ADVANCED SEARCH OVERLAY (Ctrl+K / Ctrl+Shift+F) */
let advSearchIndex = 0;

function openAdvancedSearch() {
  const genres = new Set();
  (appState.data.games || []).forEach(g => (g.genre || '').split(',').map(x => x.trim()).filter(Boolean).forEach(x => genres.add(x)));
  const gSel = document.getElementById('advGenre');
  if (gSel) gSel.innerHTML = `<option value="all">Any Genre</option>${[...genres].sort().map(gn => `<option value="${esc(gn)}">${esc(gn)}</option>`).join('')}`;
  const cSel = document.getElementById('advCollection');
  if (cSel) {
    const scs = (appState.data.smartCollections || []).map(sc => `<option value="SMART:${sc.id}">Smart: ${esc(sc.name)}</option>`).join('');
    const mcs = (appState.data.collections || []).map(c => `<option value="${esc(c)}">${esc(c)}</option>`).join('');
    cSel.innerHTML = `<option value="all">Any Collection</option>${mcs}${scs}`;
  }
  advSearchIndex = 0;
  document.getElementById('advSearchBackdrop').style.display = 'grid';
  renderAdvancedSearchResults();
  setTimeout(() => {
    const inp = document.getElementById('advSearchInput');
    if (inp) { inp.focus(); inp.select(); }
  }, 30);
}

function closeAdvancedSearch() {
  document.getElementById('advSearchBackdrop').style.display = 'none';
}

function resetAdvFilters() {
  document.getElementById('advSearchInput').value = '';
  ['advGenre', 'advStatus', 'advCompletion', 'advPlaytime', 'advLauncher', 'advCollection'].forEach(id => {
    const el = document.getElementById(id);
    if (el) el.value = 'all';
  });
  renderAdvancedSearchResults();
}

function getAdvancedSearchMatches() {
  const q = (document.getElementById('advSearchInput')?.value || '').trim().toLowerCase();
  const fGenre = document.getElementById('advGenre')?.value || 'all';
  const fStatus = document.getElementById('advStatus')?.value || 'all';
  const fComp = document.getElementById('advCompletion')?.value || 'all';
  const fPt = document.getElementById('advPlaytime')?.value || 'all';
  const fLnch = document.getElementById('advLauncher')?.value || 'all';
  const fCol = document.getElementById('advCollection')?.value || 'all';
  const pnSet = new Set(appState.data.playNext || []);

  return getEnrichedLibraryGames().filter(g => {
    const meta = g.metadata || {};
    if (q) {
      const hay = [
        g.title, g.genre, g.exeName, g.launchPath, g.installDir, g.status, g.notes,
        (g.tags || []).join(' '), (g.collections || []).join(' '),
        (meta.developers || []).join(' '), (meta.publishers || []).join(' '),
        (meta.platforms || []).join(' '), meta.summary || ''
      ].join(' ').toLowerCase();
      if (!hay.includes(q)) return false;
    }
    if (fGenre !== 'all' && !(g.genre || '').toLowerCase().includes(fGenre.toLowerCase())) return false;
    if (fStatus === 'installed' && (!g.launchPath || g.exeMissing)) return false;
    if (fStatus === 'uninstalled' && (g.launchPath && !g.exeMissing)) return false;
    if (fStatus === 'favorite' && !(g.collections || []).includes('Favorites')) return false;
    if (fStatus === 'backlog' && !pnSet.has(g.id)) return false;
    if (fStatus === 'updates' && !(g.updateInfo && g.updateInfo.updateAvailable && !g.excludeUpdates)) return false;
    if (fComp !== 'all' && String(g.status || 'Unset') !== fComp) return false;
    const hrs = (g.liveTotal || 0) / 3600;
    if (fPt === '0' && hrs > 0) return false;
    if (fPt === 'lt2' && !(hrs > 0 && hrs < 2)) return false;
    if (fPt === '2to10' && !(hrs >= 2 && hrs <= 10)) return false;
    if (fPt === 'gt10' && hrs <= 10) return false;
    if (fPt === 'gt50' && hrs <= 50) return false;
    if (fLnch !== 'all') {
      const lp = String(g.launchPath || '').toLowerCase();
      if (fLnch === 'Steam' && !lp.startsWith('steam://') && !lp.includes('steamapps')) return false;
      if (fLnch === 'Epic' && !lp.startsWith('com.epicgames.launcher://')) return false;
      if (fLnch === 'GOG' && !lp.includes('gog')) return false;
      if (fLnch === 'Xbox' && !lp.includes('xboxgames')) return false;
      if (fLnch === 'Manual' && (lp.startsWith('steam://') || lp.startsWith('com.epicgames.launcher://'))) return false;
    }
    if (fCol !== 'all') {
      if (fCol.startsWith('SMART:')) {
        const sc = (appState.data.smartCollections || []).find(x => `SMART:${x.id}` === fCol);
        if (sc && !evalSmartCollection(g, sc, appState.data)) return false;
      } else if (!(g.collections || []).includes(fCol)) return false;
    }
    return true;
  });
}

function renderAdvancedSearchResults() {
  const matches = getAdvancedSearchMatches();
  if (advSearchIndex >= matches.length) advSearchIndex = Math.max(0, matches.length - 1);
  document.getElementById('advSearchCount').textContent = `${matches.length} matching game(s) — Enter: Open · Alt+Enter: Launch`;
  const box = document.getElementById('advSearchResults');
  if (!box) return;
  box.innerHTML = matches.length ? matches.slice(0, 40).map((g, i) => `
    <div class="adv-search-item ${i === advSearchIndex ? 'active' : ''}" onclick="closeAdvancedSearch(); openGameDetails('${g.id}')">
      <div style="display:flex; align-items:center; gap:10px; min-width:0;">
        ${(g.logoUrl || g.iconUrl) ? `<img src="${esc(g.logoUrl || g.iconUrl)}" style="width:32px;height:42px;object-fit:cover;border-radius:5px;" />` : `<div style="width:32px;height:42px;border-radius:5px;background:var(--pill-bg);display:grid;place-items:center;font-weight:700;font-size:11px;">${esc(g.title.slice(0,2).toUpperCase())}</div>`}
        <div style="min-width:0;">
          <div style="font-weight:600; color:var(--text-strong); white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">${esc(g.title)}</div>
          <div style="font-size:11px; color:var(--dim);">${esc(g.genre || 'PC Game')} · ${fmtHumanDur(g.liveTotal)}${g.status && g.status !== 'Unset' ? ' · ' + esc(g.status) : ''}</div>
        </div>
      </div>
      <div style="display:flex; gap:6px; flex-shrink:0;" onclick="event.stopPropagation()">
        ${g.launchPath && !g.exeMissing ? `<button class="btn play" style="padding:4px 10px; font-size:11.5px;" onclick="closeAdvancedSearch(); launchGame('${g.id}')">&#9654; Play</button>` : ''}
        <button class="btn ghost-sm" onclick="closeAdvancedSearch(); openGameDetails('${g.id}')">Details</button>
      </div>
    </div>`).join('') : '<div style="font-size:12.5px; color:var(--dim); padding:10px;">No games match these criteria.</div>';
}

/* 6. NOTIFICATION SYSTEM */
function updateNotifBadge() {
  const b = document.getElementById('notifBadgeSide');
  if (!b) return;
  const unread = (appState.data.notifications || []).filter(n => !n.read).length;
  b.textContent = unread > 99 ? '99+' : String(unread);
  b.classList.toggle('show', unread > 0);
}

function openNotificationsModal() {
  renderNotificationsList();
  document.getElementById('notifBackdrop').style.display = 'grid';
}

function closeNotificationsModal() {
  document.getElementById('notifBackdrop').style.display = 'none';
}

function renderNotificationsList() {
  const list = document.getElementById('notifList');
  if (!list) return;
  const notifs = appState.data.notifications || [];
  list.innerHTML = notifs.length ? notifs.map(n => `
    <div class="notif-item ${n.read ? '' : 'unread'}" onclick="markNotificationRead('${n.id}', '${n.gameId || ''}')">
      <div style="min-width:0; cursor:pointer;">
        <div style="display:flex; gap:6px; align-items:center;">
          <strong style="font-size:13px; color:var(--text-strong);">${esc(n.title)}</strong>
          <span class="tag-pill" style="font-size:10px;">${esc(n.category || 'system')}</span>
        </div>
        <div style="font-size:12px; color:var(--muted); margin-top:2px;">${esc(n.message || '')}</div>
        <div style="font-size:10.5px; color:var(--dim); margin-top:3px;">${n.createdAt ? new Date(n.createdAt).toLocaleString() : ''}</div>
      </div>
      ${n.read ? '' : '<span style="width:8px;height:8px;border-radius:50%;background:var(--accent);flex-shrink:0;margin-top:6px;"></span>'}
    </div>`).join('') : '<span style="font-size:12.5px; color:var(--dim);">No notifications yet.</span>';
}

async function markNotificationRead(id, gameId) {
  const out = await apiPost('/api/notifications-read', { id });
  if (!out || out.ok === false) return;
  await refresh(true);
  renderNotificationsList();
  if (gameId) { closeNotificationsModal(); openGameDetails(gameId); }
}

async function markAllNotificationsRead() {
  const out = await apiPost('/api/notifications-read', { all: true });
  if (!out || out.ok === false) return;
  await refresh(true);
  renderNotificationsList();
}

async function clearAllNotifications() {
  const out = await apiPost('/api/notifications-clear', { all: true });
  if (!out || out.ok === false) return;
  await refresh(true);
  renderNotificationsList();
}

async function toggleNotifCategory(cat) {
  const s = getSettings();
  const nc = Object.assign({}, s.notifCategories || {});
  nc[cat] = nc[cat] === false;
  await updateSetting('notifCategories', nc);
}

/* 7. COMPACT MODE & WINDOW STATE */
let lastCompactState = false;
function applyCompactModeUI(enabled) {
  document.body.classList.toggle('compact-mode', enabled);
  if (enabled && !lastCompactState) {
    openLibrary();
  }
  lastCompactState = enabled;
  const ap = document.getElementById('compactActivePill');
  if (ap) {
    const active = appState.live && appState.live.activeGame;
    ap.textContent = active ? `Playing: ${active.title}` : '';
  }
}

async function toggleCompactMode(target = null) {
  const next = target === null ? !Boolean(getSettings().compactMode) : Boolean(target);
  const out = await apiPost('/api/compact-mode', { enabled: next });
  if (!out || out.ok === false) return;
  await refresh(true);
  applyCompactModeUI(next);
  renderSettingsUI();
}

function setCompactQuickFilter(mode) {
  ['cmpTabAll', 'cmpTabFav', 'cmpTabRecent', 'cmpTabPlayNext'].forEach(id => {
    const el = document.getElementById(id);
    if (el) el.classList.remove('active');
  });
  const map = { ALL: 'cmpTabAll', FAVORITES: 'cmpTabFav', RECENT: 'cmpTabRecent', BACKLOG: 'cmpTabPlayNext' };
  const btn = document.getElementById(map[mode] || 'cmpTabAll');
  if (btn) btn.classList.add('active');
  if (mode === 'FAVORITES') {
    document.getElementById('statusFilter').value = 'favorites';
    selectedCollection = 'ALL';
  } else {
    document.getElementById('statusFilter').value = 'all';
    selectedCollection = mode;
  }
  renderFromCache();
}

async function resetWindowLayout() {
  const res = await fetch('/api/reset-window-state', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: '{}' });
  if (res.ok) showToast('Window size and bounds reset to default.');
}

/* 8. PERSONALIZED RECOMMENDATIONS ENGINE (OFFLINE RULE-BASED) */
let recOffset = 0;

function computeRecommendations(allGames) {
  const s = getSettings();
  const excluded = new Set([...(s.recExcludedGames || []), ...(s.recDismissedGames || [])]);
  const played = allGames.filter(g => g.liveTotal > 0);
  const genreWeights = {};
  const devWeights = {};
  const tagWeights = {};
  played.forEach(g => {
    const weight = (g.liveTotal / 3600) + ((g.collections || []).includes('Favorites') ? 6 : 0);
    (g.genre || '').split(',').map(x => x.trim().toLowerCase()).filter(Boolean).forEach(gn => {
      genreWeights[gn] = (genreWeights[gn] || 0) + weight;
    });
    ((g.metadata && g.metadata.developers) || []).forEach(dv => {
      const k = dv.toLowerCase();
      devWeights[k] = (devWeights[k] || 0) + weight;
    });
    (g.tags || []).forEach(t => {
      const k = t.toLowerCase();
      tagWeights[k] = (tagWeights[k] || 0) + weight;
    });
  });

  const pnSet = new Set(appState.data.playNext || []);
  const now = Date.now();
  const scored = [];
  allGames.forEach(g => {
    if (excluded.has(g.id)) return;
    if (g.isRunning) return;
    let score = 0;
    const reasons = [];
    const genres = (g.genre || '').split(',').map(x => x.trim()).filter(Boolean);
    let topGenre = '';
    let bestGw = 0;
    genres.forEach(gn => {
      const w = genreWeights[gn.toLowerCase()] || 0;
      if (w > bestGw) { bestGw = w; topGenre = gn; }
    });
    if (bestGw > 0) {
      score += Math.min(40, bestGw * 1.5);
      reasons.push(`Matches your top genre (${topGenre})`);
    }
    const devs = ((g.metadata && g.metadata.developers) || []);
    devs.forEach(dv => {
      if (devWeights[dv.toLowerCase()]) {
        score += 18;
        reasons.push(`Same developer (${dv})`);
      }
    });
    (g.tags || []).forEach(t => {
      if (tagWeights[t.toLowerCase()]) {
        score += 12;
        reasons.push(`Shares tag #${t}`);
      }
    });
    if (g.liveTotal === 0) {
      score += 20;
      reasons.push('Unplayed in your library');
    } else if (g.lastPlayedTs > 0 && ((now - g.lastPlayedTs) / 86400000) >= 30 && g.liveTotal < 18000) {
      score += 15;
      reasons.push('Not played recently — ready to revisit');
    }
    if (pnSet.has(g.id) || g.status === 'Backlog') {
      score += 16;
      reasons.push('Queued in your Play Next / Backlog');
    }
    if ((g.collections || []).includes('Favorites')) {
      score += 10;
      reasons.push('Marked as Favorite');
    }
    if (g.launchPath && !g.exeMissing) score += 8;
    if (!reasons.length && allGames.length > 0) reasons.push('Ready to launch from your library');
    scored.push({ game: g, score, reason: reasons.slice(0, 2).join(' · ') });
  });

  scored.sort((a, b) => (b.score - a.score) || a.game.title.localeCompare(b.game.title));
  if (scored.length <= 4) return scored;
  const start = recOffset % scored.length;
  const rotated = [...scored.slice(start), ...scored.slice(0, start)];
  return rotated.slice(0, 4);
}

function renderHomeRecommendationsPanel(allGames) {
  const recs = computeRecommendations(allGames);
  if (!recs.length) return '';
  return `
    <div class="home-panel" style="gap:10px;">
      <div class="home-panel-head">
        <span class="home-panel-title">Recommended From Your Library</span>
        <button class="btn ghost-sm" style="padding:3px 9px; font-size:11.5px;" onclick="rerollRecommendations()">Refresh Picks</button>
      </div>
      <div class="rec-strip">
        ${recs.map(r => {
          const g = r.game;
          const img = g.logoUrl || g.iconUrl;
          return `<div class="rec-card">
            ${img ? `<img class="rec-thumb" src="${esc(img)}" onclick="openGameDetails('${g.id}')" style="cursor:pointer;" />` : `<div class="rec-thumb" onclick="openGameDetails('${g.id}')" style="display:grid;place-items:center;font-weight:700;cursor:pointer;">${esc(g.title.slice(0,2).toUpperCase())}</div>`}
            <div style="min-width:0; flex:1;">
              <div style="font-size:13px; font-weight:600; color:var(--text-strong); white-space:nowrap; overflow:hidden; text-overflow:ellipsis; cursor:pointer;" onclick="openGameDetails('${g.id}')">${esc(g.title)}</div>
              <div class="rec-reason">${esc(r.reason)}</div>
              <div style="display:flex; gap:5px; margin-top:7px; flex-wrap:wrap;">
                ${g.launchPath && !g.exeMissing ? `<button class="btn play" style="padding:3px 9px; font-size:11px;" onclick="launchGame('${g.id}')">&#9654; Play</button>` : ''}
                <button class="btn ghost-sm" style="padding:2px 7px; font-size:10.5px;" onclick="recAction('dismiss', '${g.id}')" title="Hide recommendation">Dismiss</button>
                <button class="btn ghost-sm" style="padding:2px 7px; font-size:10.5px;" onclick="recAction('exclude', '${g.id}')" title="Never recommend this game">Exclude</button>
              </div>
            </div>
          </div>`;
        }).join('')}
      </div>
    </div>`;
}

function rerollRecommendations() {
  recOffset += 4;
  renderHomeView();
}

async function recAction(action, gameId) {
  await fetch('/api/recommendation-action', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ action, gameId })
  });
  await refresh(true);
  renderHomeView();
}

/* 9. GAMING PROFILE & SHOWCASE (VIEW + EDIT MODE) */
let profileEditMode = false;
let profileDraft = null;
let profileDirty = false;

function _getNormalizedProfile() {
  const rawP = appState.data.profile || {};
  const validOrder = ['overview', 'showcase', 'milestones'];
  const curOrder = Array.isArray(rawP.sectionOrder) ? rawP.sectionOrder.filter(k => validOrder.includes(k)) : [];
  validOrder.forEach(k => { if (!curOrder.includes(k)) curOrder.push(k); });
  return {
    name: rawP.name || rawP.displayName || 'Player',
    bio: rawP.bio || '',
    avatarUrl: rawP.avatarUrl || '',
    showcaseGames: [...(rawP.showcaseGames || rawP.showcaseGameIds || [])],
    hiddenStats: [...(rawP.hiddenStats || [])],
    sectionOrder: curOrder,
  };
}

function openProfile() {
  lastMainView = 'profile';
  selectedGameId = null;
  hideAllMainViews();
  document.getElementById('profileView').classList.add('open');
  renderFromCache();
  renderProfileView();
}

function enterProfileEditMode() {
  if (!profileEditMode || !profileDraft) {
    profileDraft = JSON.parse(JSON.stringify(_getNormalizedProfile()));
    profileDirty = false;
  }
  profileEditMode = true;
  renderProfileView();
}

function cancelProfileEditMode() {
  if (profileDirty) {
    openConfirmModal(
      'Discard Profile Edits?',
      'You have unsaved profile changes. Discard them and return to Profile view?',
      'Your previously saved profile information will remain intact.',
      'Discard Changes',
      () => {
        profileEditMode = false;
        profileDraft = null;
        profileDirty = false;
        renderProfileView();
      },
      'warn'
    );
    return;
  }
  profileEditMode = false;
  profileDraft = null;
  renderProfileView();
}

function updateProfileDraftField(key, val) {
  if (!profileDraft) profileDraft = _getNormalizedProfile();
  profileDraft[key] = val;
  profileDirty = true;
  const b = document.getElementById('profDirtyBadge');
  if (b) b.style.display = 'inline-flex';
}

function toggleDraftHiddenStat(statKey) {
  if (!profileDraft) profileDraft = _getNormalizedProfile();
  const s = new Set(profileDraft.hiddenStats || []);
  if (s.has(statKey)) s.delete(statKey);
  else s.add(statKey);
  profileDraft.hiddenStats = [...s];
  profileDirty = true;
  renderProfileView();
}

function moveDraftSection(key, delta) {
  if (!profileDraft) profileDraft = _getNormalizedProfile();
  const order = [...profileDraft.sectionOrder];
  const idx = order.indexOf(key);
  const ni = idx + delta;
  if (idx >= 0 && ni >= 0 && ni < order.length) {
    [order[idx], order[ni]] = [order[ni], order[idx]];
    profileDraft.sectionOrder = order;
    profileDirty = true;
    renderProfileView();
  }
}

function toggleDraftShowcaseGame(gid) {
  if (!profileDraft) profileDraft = _getNormalizedProfile();
  const list = [...profileDraft.showcaseGames];
  const idx = list.indexOf(gid);
  if (idx >= 0) list.splice(idx, 1);
  else if (list.length < 8) list.push(gid);
  else { showToast('Up to 8 games can be pinned in Showcase.'); return; }
  profileDraft.showcaseGames = list;
  profileDirty = true;
  renderProfileView();
}

function moveDraftShowcaseGame(gid, delta) {
  if (!profileDraft) profileDraft = _getNormalizedProfile();
  const list = [...profileDraft.showcaseGames];
  const idx = list.indexOf(gid);
  const ni = idx + delta;
  if (idx >= 0 && ni >= 0 && ni < list.length) {
    [list[idx], list[ni]] = [list[ni], list[idx]];
    profileDraft.showcaseGames = list;
    profileDirty = true;
    renderProfileView();
  }
}

async function saveProfileEditForm() {
  const nameEl = document.getElementById('profNameInp');
  const bioEl = document.getElementById('profBioInp');
  const draft = profileDraft || _getNormalizedProfile();
  const payload = {
    name: ((nameEl ? nameEl.value : draft.name) || '').trim() || 'Player',
    bio: ((bioEl ? bioEl.value : draft.bio) || '').trim(),
    avatarUrl: draft.avatarUrl || '',
    showcaseGames: draft.showcaseGames || [],
    hiddenStats: draft.hiddenStats || [],
    sectionOrder: draft.sectionOrder || ['overview', 'showcase', 'milestones'],
  };
  await saveProfilePatch(payload);
  profileEditMode = false;
  profileDraft = null;
  profileDirty = false;
  renderProfileView();
  showToast('Profile saved!');
}

function renderProfileView() {
  const pv = document.getElementById('profileView');
  if (!pv) return;
  const savedP = _getNormalizedProfile();
  const activeP = (profileEditMode && profileDraft) ? profileDraft : savedP;
  const hiddenSet = new Set(activeP.hiddenStats || []);
  const showStats = !hiddenSet.has('stats');
  const showAch = !hiddenSet.has('achievements');
  const showStreaks = !hiddenSet.has('streaks');
  const showCompleted = !hiddenSet.has('completed');

  const m = getCachedStatsModel();
  const games = getEnrichedLibraryGames();
  const byId = {};
  games.forEach(g => { byId[g.id] = g; });
  const completedCount = games.filter(g => g.status === 'Completed').length;
  const favGames = games.filter(g => (g.collections || []).includes('Favorites')).slice(0, 6);
  const pinnedIds = activeP.showcaseGames || [];
  const showcaseGames = pinnedIds.length ? pinnedIds.map(id => byId[id]).filter(Boolean) : favGames;
  const topGenre = Object.entries(games.reduce((acc, g) => {
    (g.genre || '').split(',').map(x => x.trim()).filter(Boolean).forEach(gn => { acc[gn] = (acc[gn] || 0) + (g.liveTotal || 0); });
    return acc;
  }, {})).sort((a, b) => b[1] - a[1])[0]?.[0] || '—';

  const achUnlocked = games.reduce((acc, g) => acc + (g.achievements || []).filter(a => a.unlocked).length, 0);
  const achTotal = games.reduce((acc, g) => acc + (g.achievements || []).length, 0);

  const sectionLabels = { overview: 'Lifetime Statistics', showcase: 'Pinned Showcase Games', milestones: 'Achievements & Streaks' };
  const sections = {
    overview: showStats ? `
      <div class="details-panel">
        <h4><span>Lifetime Statistics</span></h4>
        <div class="details-stats-bar">
          <div class="d-stat-box"><div class="d-stat-lbl">Total Playtime</div><div class="d-stat-val">${fmtHumanDur(m.totalLifetimeSeconds || 0)}</div></div>
          <div class="d-stat-box"><div class="d-stat-lbl">Level</div><div class="d-stat-val">Lv. ${(m.levelInfo && m.levelInfo.level) || 1}</div></div>
          <div class="d-stat-box"><div class="d-stat-lbl">Library Size</div><div class="d-stat-val">${games.length}</div></div>
          ${showCompleted ? `<div class="d-stat-box"><div class="d-stat-lbl">Completed</div><div class="d-stat-val">${completedCount}</div></div>` : ''}
          <div class="d-stat-box"><div class="d-stat-lbl">Top Genre</div><div class="d-stat-val" style="font-size:14px;">${esc(topGenre)}</div></div>
        </div>
      </div>` : '',
    showcase: `
      <div class="details-panel">
        <h4>
          <span>${pinnedIds.length ? 'Pinned Showcase Games' : 'Featured Favorites'}</span>
          <span style="font-size:11px; color:var(--dim);">${showcaseGames.length} game(s)</span>
        </h4>
        ${showcaseGames.length ? `
        <div class="profile-showcase-grid">
          ${showcaseGames.map(g => {
            const img = g.logoUrl || g.iconUrl;
            return `<div class="profile-showcase-item" onclick="openGameDetails('${g.id}')">
              ${img ? `<img class="rec-thumb" loading="lazy" decoding="async" src="${esc(img)}" style="width:44px;height:60px;" />` : `<div class="rec-thumb" style="width:44px;height:60px;display:grid;place-items:center;font-weight:700;">${esc(g.title.slice(0,2).toUpperCase())}</div>`}
              <div style="min-width:0; flex:1;">
                <strong style="color:var(--text-strong); font-size:13px; display:block; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">${esc(g.title)}</strong>
                <div style="font-size:11.5px; color:var(--dim);">${fmtHumanDur(g.liveTotal)} &bull; ${g.sessCount} session(s)</div>
                ${g.status && g.status !== 'Unset' ? `<span class="tag-pill" style="font-size:10px; margin-top:4px; display:inline-block;">${esc(g.status)}</span>` : ''}
              </div>
            </div>`;
          }).join('')}
        </div>` : `<div style="font-size:12.5px; color:var(--dim); padding:6px 0;">No showcase games pinned yet. Click <strong>Edit Profile</strong> to feature up to 8 games from your library.</div>`}
      </div>`,
    milestones: (showAch || showStreaks) ? `
      <div class="details-panel">
        <h4><span>Achievements &amp; Milestones</span></h4>
        <div class="details-stats-bar">
          ${showStreaks ? `<div class="d-stat-box"><div class="d-stat-lbl">Current Streak</div><div class="d-stat-val">${m.currentStreak || 0}d</div></div>` : ''}
          ${showStreaks ? `<div class="d-stat-box"><div class="d-stat-lbl">Longest Streak</div><div class="d-stat-val">${m.longestStreak || 0}d</div></div>` : ''}
          ${showAch ? `<div class="d-stat-box"><div class="d-stat-lbl">Achievements</div><div class="d-stat-val">${achUnlocked} / ${achTotal}</div></div>` : ''}
          <div class="d-stat-box"><div class="d-stat-lbl">Milestones</div><div class="d-stat-val">${(m.unlockedMilestones || []).length} / ${(m.milestones || []).length}</div></div>
        </div>
      </div>` : ''
  };

  const editPanelHtml = profileEditMode ? `
    <div class="profile-edit-panel">
      <div class="profile-edit-col">
        <div style="font-size:12.5px; font-weight:600; color:var(--text-strong);">Identity &amp; Avatar</div>
        <div>
          <div class="field-label" style="margin-bottom:5px;">Display Name</div>
          <input id="profNameInp" value="${esc(activeP.name)}" placeholder="Display Name" oninput="updateProfileDraftField('name', this.value)" />
        </div>
        <div>
          <div class="field-label" style="margin-bottom:5px;">Profile Description / Bio</div>
          <textarea id="profBioInp" rows="3" style="width:100%; resize:vertical;" placeholder="Write a short local player bio or favorite genres..." oninput="updateProfileDraftField('bio', this.value)">${esc(activeP.bio || '')}</textarea>
        </div>
        <div style="display:flex; gap:8px; flex-wrap:wrap; align-items:center;">
          <button class="btn ghost-sm" onclick="uploadProfileAvatar()">Upload Avatar...</button>
          ${activeP.avatarUrl ? `<button class="btn ghost-sm" onclick="updateProfileDraftField('avatarUrl', ''); renderProfileView();">Clear Avatar</button>` : ''}
        </div>
        <div style="font-size:12.5px; font-weight:600; color:var(--text-strong); margin-top:4px;">Visible Profile Blocks</div>
        <div class="setting-checks-grid">
          <label class="setting-check-pill"><input type="checkbox" ${showStats ? 'checked' : ''} onchange="toggleDraftHiddenStat('stats')" /> Stats Overview</label>
          <label class="setting-check-pill"><input type="checkbox" ${showCompleted ? 'checked' : ''} onchange="toggleDraftHiddenStat('completed')" /> Completed Count</label>
          <label class="setting-check-pill"><input type="checkbox" ${showAch ? 'checked' : ''} onchange="toggleDraftHiddenStat('achievements')" /> Achievements</label>
          <label class="setting-check-pill"><input type="checkbox" ${showStreaks ? 'checked' : ''} onchange="toggleDraftHiddenStat('streaks')" /> Streaks</label>
        </div>
      </div>
      <div class="profile-edit-col">
        <div style="font-size:12.5px; font-weight:600; color:var(--text-strong);">Section Order</div>
        <div style="display:flex; flex-direction:column; gap:5px;">
          ${activeP.sectionOrder.map((k, idx) => `
            <div class="profile-order-row">
              <span>${esc(sectionLabels[k] || k)}</span>
              <div style="display:flex; gap:4px;">
                <button class="btn ghost-sm" style="padding:2px 7px;" ${idx === 0 ? 'disabled' : ''} onclick="moveDraftSection('${k}', -1)">&#8593;</button>
                <button class="btn ghost-sm" style="padding:2px 7px;" ${idx === activeP.sectionOrder.length - 1 ? 'disabled' : ''} onclick="moveDraftSection('${k}', 1)">&#8595;</button>
              </div>
            </div>`).join('')}
        </div>
        <div style="font-size:12.5px; font-weight:600; color:var(--text-strong); margin-top:4px;">Pinned Showcase Games (${pinnedIds.length}/8)</div>
        <select class="select-input" onchange="if(this.value){ toggleDraftShowcaseGame(this.value); this.value=''; }">
          <option value="">+ Add or remove a game...</option>
          ${games.map(g => `<option value="${g.id}">${pinnedIds.includes(g.id) ? '✓ ' : ''}${esc(g.title)}</option>`).join('')}
        </select>
        <div style="display:flex; flex-direction:column; gap:4px; max-height:145px; overflow-y:auto;">
          ${pinnedIds.map((gid, idx) => {
            const gg = byId[gid];
            if (!gg) return '';
            return `<div class="profile-order-row">
              <span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">${esc(gg.title)}</span>
              <div style="display:flex; gap:4px; flex-shrink:0;">
                <button class="btn ghost-sm" style="padding:2px 6px;" ${idx === 0 ? 'disabled' : ''} onclick="moveDraftShowcaseGame('${gid}', -1)">&#8593;</button>
                <button class="btn ghost-sm" style="padding:2px 6px;" ${idx === pinnedIds.length - 1 ? 'disabled' : ''} onclick="moveDraftShowcaseGame('${gid}', 1)">&#8595;</button>
                <button class="btn ghost-sm" style="padding:2px 6px;" onclick="toggleDraftShowcaseGame('${gid}')">&#10005;</button>
              </div>
            </div>`;
          }).join('') || '<span style="font-size:11.5px; color:var(--dim);">No pinned games — Favorites will be shown automatically.</span>'}
        </div>
        <div style="display:flex; justify-content:flex-end; gap:8px; margin-top:auto; padding-top:6px;">
          <button class="btn" onclick="cancelProfileEditMode()">Cancel</button>
          <button class="btn primary" onclick="saveProfileEditForm()">Save Changes</button>
        </div>
      </div>
    </div>` : '';

  pv.innerHTML = `
    <div class="details-topbar">
      <button class="btn ghost-sm" onclick="openHome()">&larr; Home</button>
      <div style="display:flex; align-items:center; gap:8px;">
        <h2 style="font-size:16px; color:var(--text-strong); margin:0;">Gaming Profile &amp; Showcase</h2>
        <span id="profDirtyBadge" class="upd-badge" style="display:${profileDirty ? 'inline-flex' : 'none'};">Unsaved Draft</span>
      </div>
      <div style="display:flex; gap:7px; flex-wrap:wrap;">
        ${profileEditMode
          ? `<button class="btn" onclick="cancelProfileEditMode()">Cancel</button><button class="btn primary" onclick="saveProfileEditForm()">Save Changes</button>`
          : `<button class="btn ghost-sm" onclick="enterProfileEditMode()">&#9998; Edit Profile</button><button class="btn primary" onclick="openProfileExportModal()">Export Profile Card</button>`}
      </div>
    </div>

    <div class="profile-hero">
      ${activeP.avatarUrl ? `<img class="profile-avatar" src="${esc(activeP.avatarUrl)}" />` : `<div class="profile-avatar">${esc((activeP.name || 'P').slice(0, 2).toUpperCase())}</div>`}
      <div style="flex:1; min-width:220px;">
        <div style="display:flex; align-items:center; gap:10px; flex-wrap:wrap;">
          <h3 style="margin:0; font-size:19px; font-weight:700; color:var(--text-strong);">${esc(activeP.name)}</h3>
          <span class="profile-level-pill">Level ${(m.levelInfo && m.levelInfo.level) || 1}</span>
        </div>
        <div class="profile-meta-line">
          <span style="font-size:12.5px; color:var(--muted);">${esc(activeP.bio || 'Local ChronoPlay player showcase — customize with Edit Profile.')}</span>
        </div>
      </div>
    </div>

    ${editPanelHtml}
    ${activeP.sectionOrder.map(k => sections[k] || '').join('')}
  `;
}

async function saveProfilePatch(patch) {
  await fetch('/api/profile', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ profile: patch }) });
  await refresh(true);
  if (document.getElementById('settingsView').classList.contains('open')) renderSettingsProfilePane();
  if (document.getElementById('profileView').classList.contains('open')) renderProfileView();
}

async function uploadProfileAvatar() {
  const res = await fetch('/api/browse-image', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ kind: 'avatar' }) });
  const out = await res.json();
  if (out.ok && out.url) {
    if (profileEditMode && profileDraft) {
      updateProfileDraftField('avatarUrl', out.url);
      renderProfileView();
    } else {
      await saveProfilePatch({ avatarUrl: out.url });
    }
  }
}

function renderSettingsProfilePane() {
  const wrap = document.getElementById('settingsProfileContainer');
  if (!wrap) return;
  const p = _getNormalizedProfile();
  const hiddenSet = new Set(p.hiddenStats || []);
  const sectionLabels = { overview: 'Lifetime Statistics', showcase: 'Pinned Showcase Games', milestones: 'Achievements & Streaks' };
  wrap.innerHTML = `
    <div class="setting-row" style="align-items:center;">
      <div style="display:flex; align-items:center; gap:12px; min-width:0; flex:1;">
        ${p.avatarUrl ? `<img class="profile-avatar" style="width:48px;height:48px;" src="${esc(p.avatarUrl)}" />` : `<div class="profile-avatar" style="width:48px;height:48px;font-size:16px;">${esc((p.name || 'P').slice(0,2).toUpperCase())}</div>`}
        <div style="min-width:0;">
          <strong style="color:var(--text-strong); display:block;">${esc(p.name)}</strong>
          <span style="font-size:12px; color:var(--dim); display:block; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">${esc(p.bio || 'No bio set')}</span>
        </div>
      </div>
      <div style="display:flex; gap:6px;">
        <button class="btn ghost-sm" onclick="uploadProfileAvatar()">Change Avatar...</button>
        ${p.avatarUrl ? `<button class="btn ghost-sm" onclick="saveProfilePatch({avatarUrl:''})">Clear</button>` : ''}
      </div>
    </div>
    <div class="setting-row" style="flex-direction:column; align-items:stretch; gap:8px;">
      <div class="setting-info"><strong>Display Name &amp; Description</strong><span>Saved directly to your local profile</span></div>
      <div style="display:grid; grid-template-columns:1fr 1.6fr auto; gap:8px; align-items:center;">
        <input id="setProfName" value="${esc(p.name)}" placeholder="Display Name" />
        <input id="setProfBio" value="${esc(p.bio || '')}" placeholder="Player bio..." />
        <button class="btn primary" onclick="saveProfilePatch({ name: document.getElementById('setProfName').value.trim() || 'Player', bio: document.getElementById('setProfBio').value.trim() }); showToast('Profile updated.');">Save</button>
      </div>
    </div>
    <div class="setting-row" style="flex-direction:column; align-items:stretch; gap:8px;">
      <div class="setting-info"><strong>Visible Profile Modules</strong><span>Choose what appears on your Profile &amp; HTML export</span></div>
      <div class="setting-checks-grid">
        <label class="setting-check-pill"><input type="checkbox" ${!hiddenSet.has('stats') ? 'checked' : ''} onchange="toggleProfileHiddenStat('stats')" /> Stats Overview</label>
        <label class="setting-check-pill"><input type="checkbox" ${!hiddenSet.has('completed') ? 'checked' : ''} onchange="toggleProfileHiddenStat('completed')" /> Completed Count</label>
        <label class="setting-check-pill"><input type="checkbox" ${!hiddenSet.has('achievements') ? 'checked' : ''} onchange="toggleProfileHiddenStat('achievements')" /> Achievements</label>
        <label class="setting-check-pill"><input type="checkbox" ${!hiddenSet.has('streaks') ? 'checked' : ''} onchange="toggleProfileHiddenStat('streaks')" /> Streaks</label>
      </div>
    </div>
    <div class="setting-row" style="flex-direction:column; align-items:stretch; gap:8px;">
      <div class="setting-info"><strong>Profile Layout Order</strong><span>Reorder Profile display sections</span></div>
      <div style="display:flex; flex-direction:column; gap:5px;">
        ${p.sectionOrder.map((k, idx) => `
          <div class="profile-order-row">
            <span>${esc(sectionLabels[k] || k)}</span>
            <div style="display:flex; gap:4px;">
              <button class="btn ghost-sm" style="padding:2px 7px;" ${idx === 0 ? 'disabled' : ''} onclick="moveProfileSection('${k}', -1)">&#8593;</button>
              <button class="btn ghost-sm" style="padding:2px 7px;" ${idx === p.sectionOrder.length - 1 ? 'disabled' : ''} onclick="moveProfileSection('${k}', 1)">&#8595;</button>
            </div>
          </div>`).join('')}
      </div>
    </div>
  `;
}

function askResetSettings(category = 'all') {
  const isAll = category === 'all';
  const title = isAll ? 'Reset All Settings' : `Reset ${category.charAt(0).toUpperCase() + category.slice(1)} Settings`;
  const msg = isAll
    ? 'Restore all appearance, layout, library, tracking, notification, and controller settings to factory defaults?'
    : `Restore all settings in the ${category} category back to defaults?`;
  openConfirmModal(
    title,
    msg,
    'Your games, playtime sessions, collections, Vault snapshots, and custom fonts will not be removed.',
    'Reset Settings',
    async () => {
      const res = await fetch('/api/reset-settings', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ category })
      });
      const out = await res.json();
      if (out.ok) {
        await refresh(true);
        applyThemeUI(appState.data.theme);
        if (category === 'layout' || category === 'all') applyDefaultFilterToToolbar();
        renderSettingsUI();
        showToast(`${title} restored.`);
      }
    },
    'warn'
  );
}

async function toggleProfileHiddenStat(key) {
  const p = _getNormalizedProfile();
  const cur = new Set(p.hiddenStats || []);
  if (cur.has(key)) cur.delete(key); else cur.add(key);
  await saveProfilePatch({ hiddenStats: [...cur] });
}

async function moveProfileSection(key, delta) {
  const p = appState.data.profile || {};
  const order = [...(p.sectionOrder || ['overview', 'showcase', 'milestones'])];
  const idx = order.indexOf(key);
  const ni = idx + delta;
  if (idx >= 0 && ni >= 0 && ni < order.length) {
    [order[idx], order[ni]] = [order[ni], order[idx]];
    await saveProfilePatch({ sectionOrder: order });
  }
}

/* 9B. GAMING IDENTITY CARD STUDIO & HIGH-RES PNG/HTML EXPORT */
const EXPORT_ASPECT_PRESETS = {
  discord:   { label: 'Discord Card (1200 x 675)', width: 1200, height: 675 },
  social:    { label: 'Social Banner (1200 x 630)', width: 1200, height: 630 },
  square:    { label: 'Square Post (1080 x 1080)', width: 1080, height: 1080 },
  showcase:  { label: 'Profile Showcase (1100 x 860)', width: 1100, height: 860 },
  wallpaper: { label: 'HD Wallpaper (1920 x 1080)', width: 1920, height: 1080 }
};

const EXPORT_BG_PRESETS = [
  { hex: '#0d0f17', name: 'Midnight Obsidian' },
  { hex: '#111622', name: 'ChronoPlay Slate' },
  { hex: '#090b10', name: 'Graphite Matte' },
  { hex: '#141122', name: 'Deep Indigo' }
];

const EXPORT_STAT_DEFS = [
  { id: 'totalPlaytime', label: 'Total Playtime' },
  { id: 'gamesOwned', label: 'Total Games Owned' },
  { id: 'gamesPlayed', label: 'Games Played' },
  { id: 'gamesCompleted', label: 'Games Completed' },
  { id: 'achievementsUnlocked', label: 'Achievements Unlocked' },
  { id: 'achievementPct', label: 'Achievement Completion %' },
  { id: 'currentStreak', label: 'Current Streak' },
  { id: 'longestStreak', label: 'Longest Streak' },
  { id: 'totalSessions', label: 'Total Gaming Sessions' }
];

let _exportPrefsDraft = null;
let _exportImgCache = {};
let _exportRenderSeq = 0;

function getProfileExportPrefs() {
  const saved = (appState.data.profile && appState.data.profile.exportPrefs) || {};
  return Object.assign({
    cardBg: '#0d0f17',
    transparentBg: false,
    bgGradient: true,
    bgImageMode: 'none',
    bgImageUrl: '',
    bgDim: 0.68,
    accentColor: '',
    avatarSize: 'md',
    layoutStyle: 'showcase',
    aspectPreset: 'discord',
    resolutionScale: 2,
    showBio: true,
    showMemberSince: true,
    showLevel: true,
    showXp: true,
    showStreaks: true,
    showMilestones: true,
    visibleStats: EXPORT_STAT_DEFS.map(d => d.id),
    featuredGameIds: [],
    maxFeaturedGames: 4,
    selectedAchievements: []
  }, _exportPrefsDraft || saved);
}

function buildProfileCardRenderModel(ep) {
  const prof = _getNormalizedProfile();
  const s = getSettings();
  const m = getCachedStatsModel();
  const games = getEnrichedLibraryGames();
  const byId = {};
  games.forEach(g => { byId[g.id] = g; });

  const accent = (ep.accentColor || s.accentColor || '#5e6ad2').trim() || '#5e6ad2';
  const totalAch = games.reduce((a, g) => a + (g.achievements || []).length, 0);
  const unlockedAch = games.reduce((a, g) => a + (g.achievements || []).filter(x => x.unlocked).length, 0);
  const achPct = totalAch > 0 ? Math.round((unlockedAch / totalAch) * 100) : null;
  const playedCount = games.filter(g => (g.liveTotal || 0) > 0).length;
  const completedCount = games.filter(g => g.status === 'Completed').length;
  const hasStatusTracking = games.some(g => g.status && g.status !== 'Unset');
  const memberSince = (appState.data.profile && appState.data.profile.createdAt) || '';

  const vis = new Set(ep.visibleStats || []);
  const statItems = [];
  if (vis.has('totalPlaytime') && (m.totalLifetimeSeconds || 0) > 0) statItems.push({ label: 'Total Playtime', value: fmtHumanDur(m.totalLifetimeSeconds) });
  if (vis.has('gamesOwned')) statItems.push({ label: 'Games Owned', value: String(games.length) });
  if (vis.has('gamesPlayed') && games.length > 0) statItems.push({ label: 'Games Played', value: String(playedCount) });
  if (vis.has('gamesCompleted') && (completedCount > 0 || hasStatusTracking)) statItems.push({ label: 'Completed', value: String(completedCount) });
  if (vis.has('achievementsUnlocked') && totalAch > 0) statItems.push({ label: 'Achievements', value: `${unlockedAch} / ${totalAch}` });
  if (vis.has('achievementPct') && achPct !== null) statItems.push({ label: 'Completion', value: `${achPct}%` });
  if (vis.has('currentStreak') && ep.showStreaks) statItems.push({ label: 'Current Streak', value: `${m.currentStreak || 0}d` });
  if (vis.has('longestStreak') && ep.showStreaks) statItems.push({ label: 'Longest Streak', value: `${m.longestStreak || 0}d` });
  if (vis.has('totalSessions') && (m.cleanSess || []).length > 0) statItems.push({ label: 'Sessions', value: String(m.cleanSess.length) });

  const featIds = (ep.featuredGameIds && ep.featuredGameIds.length) ? ep.featuredGameIds : (prof.showcaseGames || []);
  let featGames = featIds.map(id => byId[id]).filter(Boolean);
  if (!featGames.length) {
    const favs = games.filter(g => (g.collections || []).includes('Favorites'));
    featGames = (favs.length ? favs : [...games].sort((a, b) => (b.liveTotal || 0) - (a.liveTotal || 0)));
  }
  featGames = featGames.slice(0, Number(ep.maxFeaturedGames || 4));

  // Build selected achievements list or fallback to top unlocked
  const allAchChoices = [];
  games.forEach(g => {
    (g.achievements || []).forEach(a => {
      if (a.title) allAchChoices.push({ gameId: g.id, gameTitle: g.title, title: a.title, unlocked: Boolean(a.unlocked), unlockedAt: a.unlockedAt || '' });
    });
  });

  let showcasedAch = [];
  if (ep.selectedAchievements && ep.selectedAchievements.length) {
    ep.selectedAchievements.forEach(pick => {
      const match = allAchChoices.find(a => a.gameId === pick.gameId && a.title === pick.title);
      if (match) showcasedAch.push(match);
    });
  } else {
    showcasedAch = allAchChoices.filter(a => a.unlocked).slice(0, 4);
  }
  const milestones = ep.showMilestones ? (m.unlockedMilestones || []).slice(0, 3) : [];

  let bgUrl = '';
  if (ep.bgImageMode === 'custom' && ep.bgImageUrl) bgUrl = ep.bgImageUrl;
  else if (ep.bgImageMode === 'featured') {
    const bgSource = featGames[0] || [...games].sort((a, b) => (b.liveTotal || 0) - (a.liveTotal || 0))[0];
    if (bgSource) bgUrl = bgSource.bannerUrl || bgSource.logoUrl || '';
  }

  return {
    prof, ep, accent, m, games, statItems, featGames, showcasedAch, allAchChoices, milestones,
    memberSince, bgUrl, totalAch, unlockedAch, achPct
  };
}

function _loadCanvasImg(src) {
  return new Promise(resolve => {
    if (!src) { resolve(null); return; }
    if (_exportImgCache[src] !== undefined) { resolve(_exportImgCache[src]); return; }
    const img = new Image();
    img.crossOrigin = 'anonymous';
    img.onload = () => { _exportImgCache[src] = img; resolve(img); };
    img.onerror = () => { _exportImgCache[src] = null; resolve(null); };
    img.src = src;
  });
}

async function _resolveCardImages(model) {
  const urls = [];
  if (model.prof.avatarUrl) urls.push(model.prof.avatarUrl);
  if (model.bgUrl) urls.push(model.bgUrl);
  model.featGames.forEach(g => {
    const u = g.logoUrl || g.iconUrl;
    if (u) urls.push(u);
  });
  const extUrls = urls.filter(u => /^https?:\/\//i.test(u));
  let resolvedMap = {};
  if (extUrls.length) {
    try {
      const r = await fetch('/api/profile-export-prepare', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ urls: extUrls })
      });
      const out = await r.json();
      if (out && out.resolved) resolvedMap = out.resolved;
    } catch (e) {}
  }
  const mapUrl = (u) => resolvedMap[u] || u;
  const imgMap = {};
  await Promise.all(urls.map(async u => {
    const localU = mapUrl(u);
    imgMap[u] = await _loadCanvasImg(localU);
  }));
  return imgMap;
}

function _roundRectPath(ctx, x, y, w, h, r) {
  const rad = Math.min(r, w / 2, h / 2);
  ctx.beginPath();
  ctx.moveTo(x + rad, y);
  ctx.arcTo(x + w, y, x + w, y + h, rad);
  ctx.arcTo(x + w, y + h, x, y + h, rad);
  ctx.arcTo(x, y + h, x, y, rad);
  ctx.arcTo(x, y, x + w, y, rad);
  ctx.closePath();
}

function _drawCoverCrop(ctx, img, x, y, w, h, r) {
  ctx.save();
  _roundRectPath(ctx, x, y, w, h, r);
  ctx.clip();
  const scale = Math.max(w / img.width, h / img.height);
  const dw = img.width * scale;
  const dh = img.height * scale;
  ctx.drawImage(img, x + (w - dw) / 2, y + (h - dh) / 2, dw, dh);
  ctx.restore();
}

function _truncText(ctx, text, maxW) {
  const str = String(text || '');
  if (ctx.measureText(str).width <= maxW) return str;
  let lo = 0, hi = str.length;
  while (lo < hi) {
    const mid = (lo + hi + 1) >> 1;
    if (ctx.measureText(str.slice(0, mid) + '...').width <= maxW) lo = mid;
    else hi = mid - 1;
  }
  return lo > 0 ? str.slice(0, lo) + '...' : '';
}

function _drawStarIcon(ctx, cx, cy, r, color) {
  ctx.save();
  ctx.fillStyle = color;
  ctx.beginPath();
  for (let i = 0; i < 10; i++) {
    const rad = i % 2 === 0 ? r : r * 0.44;
    const ang = (Math.PI / 5) * i - Math.PI / 2;
    const px = cx + Math.cos(ang) * rad;
    const py = cy + Math.sin(ang) * rad;
    if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
  }
  ctx.closePath();
  ctx.fill();
  ctx.restore();
}

async function drawProfileExportCard(canvas, scaleOverride = null) {
  const seq = ++_exportRenderSeq;
  const ep = getProfileExportPrefs();
  const preset = EXPORT_ASPECT_PRESETS[ep.aspectPreset] || EXPORT_ASPECT_PRESETS.discord;
  const scale = scaleOverride || Number(ep.resolutionScale || 2);
  const W = preset.width;
  const H = preset.height;

  const model = buildProfileCardRenderModel(ep);
  const imgMap = await _resolveCardImages(model);
  if (seq !== _exportRenderSeq) return;

  canvas.width = Math.round(W * scale);
  canvas.height = Math.round(H * scale);
  const ctx = canvas.getContext('2d');
  ctx.save();
  ctx.scale(scale, scale);
  ctx.clearRect(0, 0, W, H);

  const fontUi = '"Segoe UI Variable Text", "Segoe UI", system-ui, sans-serif';
  const accent = model.accent;

  // 1. Background Surface
  if (!ep.transparentBg) {
    ctx.fillStyle = ep.cardBg || '#0d0f17';
    _roundRectPath(ctx, 0, 0, W, H, 12);
    ctx.fill();
  }
  if (model.bgUrl && imgMap[model.bgUrl]) {
    _drawCoverCrop(ctx, imgMap[model.bgUrl], 0, 0, W, H, 12);
    if (!ep.transparentBg) {
      ctx.fillStyle = `rgba(10, 12, 18, ${ep.bgDim ?? 0.68})`;
      _roundRectPath(ctx, 0, 0, W, H, 12);
      ctx.fill();
    }
  }
  if (ep.bgGradient && !ep.transparentBg) {
    const grad = ctx.createLinearGradient(0, 0, W, H);
    grad.addColorStop(0, accent + '1c');
    grad.addColorStop(0.45, 'rgba(0,0,0,0)');
    grad.addColorStop(1, 'rgba(0,0,0,0.28)');
    ctx.fillStyle = grad;
    _roundRectPath(ctx, 0, 0, W, H, 12);
    ctx.fill();
  }
  // Crisp outer structural border + subtle top accent hairline
  ctx.strokeStyle = 'rgba(255,255,255,0.12)';
  ctx.lineWidth = 1.5;
  _roundRectPath(ctx, 0.75, 0.75, W - 1.5, H - 1.5, 12);
  ctx.stroke();

  const pad = Math.round(W * 0.032);
  const innerW = W - pad * 2;
  const isCompact = ep.layoutStyle === 'compact';
  const avPx = ep.avatarSize === 'sm' ? 68 : (ep.avatarSize === 'lg' ? 110 : 88);

  // 2. Identity Header
  const headY = pad;
  const avImg = model.prof.avatarUrl ? imgMap[model.prof.avatarUrl] : null;
  if (avImg) {
    _drawCoverCrop(ctx, avImg, pad, headY, avPx, avPx, 10);
  } else {
    ctx.fillStyle = 'rgba(255,255,255,0.06)';
    _roundRectPath(ctx, pad, headY, avPx, avPx, 10);
    ctx.fill();
    ctx.fillStyle = '#e5e7eb';
    ctx.font = `700 ${Math.round(avPx * 0.34)}px ${fontUi}`;
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText((model.prof.name || 'P').slice(0, 2).toUpperCase(), pad + avPx / 2, headY + avPx / 2);
  }
  ctx.strokeStyle = 'rgba(255,255,255,0.22)';
  ctx.lineWidth = 1.5;
  _roundRectPath(ctx, pad, headY, avPx, avPx, 10);
  ctx.stroke();

  const idX = pad + avPx + 20;
  const idMaxW = innerW - avPx - 20;
  ctx.textAlign = 'left';
  ctx.textBaseline = 'top';
  ctx.fillStyle = '#ffffff';
  const nameFontPx = W >= 1600 ? 36 : (isCompact ? 26 : 30);
  ctx.font = `700 ${nameFontPx}px ${fontUi}`;
  const cleanName = _truncText(ctx, model.prof.name || 'Player', idMaxW - 150);
  ctx.fillText(cleanName, idX, headY + 2);
  const nameW = ctx.measureText(cleanName).width;

  if (ep.showLevel) {
    const lvlTxt = `LV ${model.m.levelInfo ? model.m.levelInfo.level : 1}`;
    ctx.font = `700 13px ${fontUi}`;
    const pillW = ctx.measureText(lvlTxt).width + 20;
    const pillX = Math.min(pad + innerW - pillW, idX + nameW + 14);
    const pillY = headY + Math.round((nameFontPx - 24) / 2) + 2;
    ctx.fillStyle = accent + '26';
    _roundRectPath(ctx, pillX, pillY, pillW, 24, 6);
    ctx.fill();
    ctx.strokeStyle = accent;
    ctx.lineWidth = 1;
    ctx.stroke();
    ctx.fillStyle = '#ffffff';
    ctx.textBaseline = 'middle';
    ctx.fillText(lvlTxt, pillX + 10, pillY + 12.5);
    ctx.textBaseline = 'top';
  }

  let curIdY = headY + nameFontPx + 7;
  if (ep.showBio && model.prof.bio) {
    ctx.fillStyle = '#cbd5e1';
    ctx.font = `400 14px ${fontUi}`;
    ctx.fillText(_truncText(ctx, model.prof.bio, idMaxW), idX, curIdY);
    curIdY += 20;
  }

  const metaParts = [];
  if (ep.showMemberSince && model.memberSince) metaParts.push(`Member since ${model.memberSince}`);
  if (model.totalAch > 0 && ep.visibleStats.includes('achievementPct')) metaParts.push(`${model.achPct}% Achievements`);
  if (metaParts.length) {
    ctx.fillStyle = '#94a3b8';
    ctx.font = `500 12.5px ${fontUi}`;
    ctx.fillText(metaParts.join('  •  '), idX, curIdY);
    curIdY += 18;
  }

  if (ep.showXp && model.m.xpEnabled) {
    const li = model.m.levelInfo || { level: 1, xpInLevel: 0, xpForNext: 100, totalXp: 0, progressPct: 0 };
    const barW = Math.min(360, idMaxW);
    const barY = Math.max(curIdY + 4, headY + avPx - 20);
    ctx.fillStyle = '#94a3b8';
    ctx.font = `600 11.5px ${fontUi}`;
    ctx.fillText(`${Number(model.m.totalXp || 0).toLocaleString()} XP`, idX, barY - 16);
    ctx.textAlign = 'right';
    ctx.fillText(`${li.xpInLevel} / ${li.xpForNext} XP to Lv.${li.level + 1}`, idX + barW, barY - 16);
    ctx.textAlign = 'left';
    ctx.fillStyle = 'rgba(255,255,255,0.10)';
    _roundRectPath(ctx, idX, barY, barW, 7, 4);
    ctx.fill();
    ctx.fillStyle = accent;
    _roundRectPath(ctx, idX, barY, Math.max(8, Math.round(barW * ((li.progressPct || 0) / 100))), 7, 4);
    ctx.fill();
  }

  let bodyY = Math.max(headY + avPx + 22, curIdY + 26);
  ctx.strokeStyle = 'rgba(255,255,255,0.09)';
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(pad, bodyY - 10);
  ctx.lineTo(W - pad, bodyY - 10);
  ctx.stroke();

  // Branding footer height reserve
  const footH = 26;
  const availH = H - bodyY - pad - footH;

  // 3. Stats Section
  const statsList = model.statItems.slice(0, isCompact ? 6 : 9);
  const drawStatsBlock = (bx, by, bw, cols) => {
    if (!statsList.length) return by;
    ctx.fillStyle = '#94a3b8';
    ctx.font = `700 11px ${fontUi}`;
    ctx.fillText('PLAYER STATISTICS', bx, by);
    let sy = by + 18;
    const gap = 10;
    const cellW = (bw - gap * (cols - 1)) / cols;
    const cellH = isCompact ? 54 : 60;
    statsList.forEach((st, i) => {
      const col = i % cols;
      const row = Math.floor(i / cols);
      const cx = bx + col * (cellW + gap);
      const cy = sy + row * (cellH + gap);
      ctx.fillStyle = 'rgba(255,255,255,0.04)';
      _roundRectPath(ctx, cx, cy, cellW, cellH, 8);
      ctx.fill();
      ctx.strokeStyle = 'rgba(255,255,255,0.08)';
      ctx.stroke();
      ctx.fillStyle = '#94a3b8';
      ctx.font = `600 11px ${fontUi}`;
      ctx.fillText(_truncText(ctx, st.label, cellW - 18), cx + 10, cy + 10);
      ctx.fillStyle = '#ffffff';
      ctx.font = `700 19px ${fontUi}`;
      ctx.fillText(_truncText(ctx, st.value, cellW - 18), cx + 10, cy + 28);
    });
    const rowsUsed = Math.ceil(statsList.length / cols);
    return sy + rowsUsed * (cellH + gap) + 8;
  };

  // 4. Featured Games Block
  const drawGamesBlock = (gx, gy, gw, cols) => {
    if (!model.featGames.length) return gy;
    ctx.fillStyle = '#94a3b8';
    ctx.font = `700 11px ${fontUi}`;
    ctx.fillText('FEATURED GAMES', gx, gy);
    let cy0 = gy + 18;
    const gap = 10;
    const cardW = (gw - gap * (cols - 1)) / cols;
    const cardH = 74;
    model.featGames.forEach((g, i) => {
      const col = i % cols;
      const row = Math.floor(i / cols);
      const cx = gx + col * (cardW + gap);
      const cy = cy0 + row * (cardH + gap);
      ctx.fillStyle = 'rgba(255,255,255,0.04)';
      _roundRectPath(ctx, cx, cy, cardW, cardH, 8);
      ctx.fill();
      ctx.strokeStyle = 'rgba(255,255,255,0.08)';
      ctx.stroke();
      const covW = 44, covH = 58;
      const imgUrl = g.logoUrl || g.iconUrl;
      const gImg = imgUrl ? imgMap[imgUrl] : null;
      if (gImg) {
        _drawCoverCrop(ctx, gImg, cx + 8, cy + 8, covW, covH, 5);
      } else {
        ctx.fillStyle = 'rgba(255,255,255,0.07)';
        _roundRectPath(ctx, cx + 8, cy + 8, covW, covH, 5);
        ctx.fill();
        ctx.fillStyle = accent;
        ctx.font = `700 14px ${fontUi}`;
        ctx.textAlign = 'center';
        ctx.textBaseline = 'middle';
        ctx.fillText((g.title || 'G').slice(0, 2).toUpperCase(), cx + 8 + covW / 2, cy + 8 + covH / 2);
        ctx.textAlign = 'left';
        ctx.textBaseline = 'top';
      }
      const tx = cx + covW + 18;
      const tmaxW = cardW - covW - 26;
      ctx.fillStyle = '#ffffff';
      ctx.font = `600 13.5px ${fontUi}`;
      ctx.fillText(_truncText(ctx, g.title, tmaxW), tx, cy + 12);
      const pt = g.liveTotal > 0 ? fmtHumanDur(g.liveTotal) : 'Unplayed';
      const stTxt = (g.status && g.status !== 'Unset') ? g.status : '';
      ctx.fillStyle = '#cbd5e1';
      ctx.font = `500 11.5px ${fontUi}`;
      ctx.fillText(_truncText(ctx, stTxt ? `${pt} • ${stTxt}` : pt, tmaxW), tx, cy + 31);
      const achs = g.achievements || [];
      if (achs.length) {
        const done = achs.filter(a => a.unlocked).length;
        ctx.fillStyle = accent;
        ctx.font = `600 11px ${fontUi}`;
        ctx.fillText(`${done}/${achs.length} achievements (${Math.round((done / achs.length) * 100)}%)`, tx, cy + 49);
      }
    });
    const rowsUsed = Math.ceil(model.featGames.length / cols);
    return cy0 + rowsUsed * (cardH + gap) + 8;
  };

  // 5. Achievements & Milestones Block
  const drawAchBlock = (ax, ay, aw, cols) => {
    const items = [];
    model.showcasedAch.forEach(a => items.push({ title: a.title, sub: a.gameTitle, kind: 'ach' }));
    model.milestones.forEach(ms => items.push({ title: ms.title, sub: ms.date || 'Milestone Reached', kind: 'ms' }));
    if (!items.length) return ay;
    ctx.fillStyle = '#94a3b8';
    ctx.font = `700 11px ${fontUi}`;
    ctx.fillText('ACHIEVEMENTS & MILESTONES', ax, ay);
    let cy0 = ay + 18;
    const gap = 10;
    const cardW = (aw - gap * (cols - 1)) / cols;
    const cardH = 52;
    const maxItems = cols * 2;
    items.slice(0, maxItems).forEach((it, i) => {
      const col = i % cols;
      const row = Math.floor(i / cols);
      const cx = ax + col * (cardW + gap);
      const cy = cy0 + row * (cardH + gap);
      ctx.fillStyle = 'rgba(255,255,255,0.035)';
      _roundRectPath(ctx, cx, cy, cardW, cardH, 7);
      ctx.fill();
      ctx.strokeStyle = 'rgba(255,255,255,0.08)';
      ctx.stroke();
      _drawStarIcon(ctx, cx + 20, cy + cardH / 2, 8, it.kind === 'ms' ? '#fbbf24' : accent);
      const tx = cx + 36;
      const tmax = cardW - 44;
      ctx.fillStyle = '#ffffff';
      ctx.font = `600 12.5px ${fontUi}`;
      ctx.fillText(_truncText(ctx, it.title, tmax), tx, cy + 10);
      ctx.fillStyle = '#94a3b8';
      ctx.font = `400 11px ${fontUi}`;
      ctx.fillText(_truncText(ctx, it.sub, tmax), tx, cy + 28);
    });
    const rowsUsed = Math.ceil(Math.min(items.length, maxItems) / cols);
    return cy0 + rowsUsed * (cardH + gap);
  };

  // Arrange layout cleanly without clipping
  if (isCompact && W >= 1100) {
    const leftW = Math.round(innerW * 0.45);
    const rightX = pad + leftW + 20;
    const rightW = innerW - leftW - 20;
    const nextLy = drawStatsBlock(pad, bodyY, leftW, 2);
    if (nextLy + 76 < H - pad - footH) drawAchBlock(pad, nextLy + 4, leftW, 1);
    const rCols = (rightW >= 460 && model.featGames.length > 3) ? 2 : 1;
    drawGamesBlock(rightX, bodyY, rightW, rCols);
  } else {
    const statCols = Math.min(statsList.length || 1, W >= 1400 ? 5 : (W >= 1000 ? 4 : 3));
    let ny = drawStatsBlock(pad, bodyY, innerW, statCols);
    const gameCols = Math.min(model.featGames.length || 1, W >= 1400 ? 3 : 2);
    if (ny + 90 < H - pad - footH) ny = drawGamesBlock(pad, ny + 4, innerW, gameCols);
    const achCols = W >= 1200 ? 3 : 2;
    if (ny + 72 < H - pad - footH) drawAchBlock(pad, ny + 4, innerW, achCols);
  }

  // Footer
  ctx.fillStyle = '#64748b';
  ctx.font = `500 11.5px ${fontUi}`;
  ctx.textAlign = 'left';
  ctx.fillText('ChronoPlay PC — Local Gamer Identity Card', pad, H - pad - 12);
  ctx.textAlign = 'right';
  ctx.fillText(`${W} × ${H}`, W - pad, H - pad - 12);
  ctx.restore();
}

function openProfileExportModal() {
  _exportPrefsDraft = JSON.parse(JSON.stringify(getProfileExportPrefs()));
  renderProfileExportControls();
  document.getElementById('profExportBackdrop').style.display = 'grid';
  refreshProfileExportPreview();
}

function closeProfileExportModal() {
  document.getElementById('profExportBackdrop').style.display = 'none';
}

function refreshProfileExportPreview() {
  const cv = document.getElementById('profExportPreviewCanvas');
  const ep = getProfileExportPrefs();
  const pr = EXPORT_ASPECT_PRESETS[ep.aspectPreset] || EXPORT_ASPECT_PRESETS.discord;
  const sc = Number(ep.resolutionScale || 2);
  const rd = document.getElementById('profExportResReadout');
  if (rd) rd.textContent = `${pr.width * sc} × ${pr.height * sc} px PNG (${pr.label}, ${sc}x Scale)`;
  if (cv) drawProfileExportCard(cv, sc);
}

async function updateProfileExportPref(key, val, rerenderControls = false) {
  if (!_exportPrefsDraft) _exportPrefsDraft = getProfileExportPrefs();
  _exportPrefsDraft[key] = val;
  if (rerenderControls) renderProfileExportControls();
  refreshProfileExportPreview();
  await saveProfilePatch({ exportPrefs: _exportPrefsDraft });
}

function toggleExportStatKey(statId) {
  const ep = getProfileExportPrefs();
  const set = new Set(ep.visibleStats || []);
  if (set.has(statId)) set.delete(statId); else set.add(statId);
  updateProfileExportPref('visibleStats', [...set], false);
}

function toggleExportFeaturedGame(gid) {
  const ep = getProfileExportPrefs();
  const list = [...(ep.featuredGameIds || [])];
  const idx = list.indexOf(gid);
  if (idx >= 0) list.splice(idx, 1);
  else if (list.length < 6) list.push(gid);
  updateProfileExportPref('featuredGameIds', list, true);
}

function toggleExportAchievementPick(gameId, title) {
  const ep = getProfileExportPrefs();
  const list = [...(ep.selectedAchievements || [])];
  const idx = list.findIndex(a => a.gameId === gameId && a.title === title);
  if (idx >= 0) list.splice(idx, 1);
  else if (list.length < 6) list.push({ gameId, title });
  updateProfileExportPref('selectedAchievements', list, true);
}

async function uploadExportCardBgImage() {
  const res = await fetch('/api/browse-image', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ kind: 'cardbg' }) });
  const out = await res.json();
  if (out.ok && out.url) {
    if (!_exportPrefsDraft) _exportPrefsDraft = getProfileExportPrefs();
    _exportPrefsDraft.bgImageMode = 'custom';
    _exportPrefsDraft.bgImageUrl = out.url;
    renderProfileExportControls();
    refreshProfileExportPreview();
    await saveProfilePatch({ exportPrefs: _exportPrefsDraft });
  }
}

async function resetProfileExportPrefs() {
  _exportPrefsDraft = null;
  await saveProfilePatch({ exportPrefs: {} });
  _exportPrefsDraft = JSON.parse(JSON.stringify(getProfileExportPrefs()));
  renderProfileExportControls();
  refreshProfileExportPreview();
  showToast('Card layout reset to defaults.');
}

function renderProfileExportControls() {
  const wrap = document.getElementById('profExportControls');
  if (!wrap) return;
  const ep = getProfileExportPrefs();
  const model = buildProfileCardRenderModel(ep);
  const visSet = new Set(ep.visibleStats || []);
  const featSet = new Set(ep.featuredGameIds || []);
  const achPicks = ep.selectedAchievements || [];

  wrap.innerHTML = `
    <div style="display:grid; grid-template-columns:1fr 1fr; gap:8px;">
      <div>
        <div class="field-label" style="margin-bottom:4px;">Export Dimensions</div>
        <select class="select-input" onchange="updateProfileExportPref('aspectPreset', this.value, false)">
          ${Object.entries(EXPORT_ASPECT_PRESETS).map(([k, v]) => `<option value="${k}" ${ep.aspectPreset === k ? 'selected' : ''}>${esc(v.label)}</option>`).join('')}
        </select>
      </div>
      <div>
        <div class="field-label" style="margin-bottom:4px;">Layout Style &amp; Resolution</div>
        <div style="display:flex; gap:5px;">
          <select class="select-input" onchange="updateProfileExportPref('layoutStyle', this.value, false)">
            <option value="showcase" ${ep.layoutStyle === 'showcase' ? 'selected' : ''}>Showcase</option>
            <option value="compact" ${ep.layoutStyle === 'compact' ? 'selected' : ''}>Compact Banner</option>
            <option value="detailed" ${ep.layoutStyle === 'detailed' ? 'selected' : ''}>Detailed Bento</option>
          </select>
          <select class="select-input" style="width:70px;" onchange="updateProfileExportPref('resolutionScale', Number(this.value), false)">
            <option value="1" ${Number(ep.resolutionScale) === 1 ? 'selected' : ''}>1x</option>
            <option value="2" ${Number(ep.resolutionScale || 2) === 2 ? 'selected' : ''}>2x</option>
          </select>
        </div>
      </div>
    </div>

    <div>
      <div class="field-label" style="margin-bottom:5px;">Background, Accent &amp; Avatar Size</div>
      <div style="display:flex; gap:6px; align-items:center; flex-wrap:wrap;">
        ${EXPORT_BG_PRESETS.map(b => `<button class="swatch-btn" style="background:${b.hex}; outline:${ep.cardBg === b.hex ? '2px solid var(--accent)' : 'none'};" title="${b.name}" onclick="updateProfileExportPref('cardBg', '${b.hex}', true)"></button>`).join('')}
        <input type="color" value="${esc(ep.cardBg || '#0d0f17')}" title="Custom Background" style="width:28px;height:22px;padding:0;border:none;background:transparent;" onchange="updateProfileExportPref('cardBg', this.value, false)" />
        <input type="color" value="${esc(model.accent)}" title="Accent Color" style="width:28px;height:22px;padding:0;border:none;background:transparent;" onchange="updateProfileExportPref('accentColor', this.value, false)" />
        <button class="btn ghost-sm" onclick="updateProfileExportPref('accentColor', '', true)">App Accent</button>
        <select class="select-input" style="width:92px;" onchange="updateProfileExportPref('avatarSize', this.value, false)">
          <option value="sm" ${ep.avatarSize === 'sm' ? 'selected' : ''}>Sm Avatar</option>
          <option value="md" ${ep.avatarSize === 'md' ? 'selected' : ''}>Md Avatar</option>
          <option value="lg" ${ep.avatarSize === 'lg' ? 'selected' : ''}>Lg Avatar</option>
        </select>
      </div>
      <div style="display:flex; gap:6px; align-items:center; flex-wrap:wrap; margin-top:6px;">
        <select class="select-input" style="width:165px;" onchange="updateProfileExportPref('bgImageMode', this.value, true)">
          <option value="none" ${ep.bgImageMode === 'none' ? 'selected' : ''}>No Background Art</option>
          <option value="featured" ${ep.bgImageMode === 'featured' ? 'selected' : ''}>Featured Game Art</option>
          <option value="custom" ${ep.bgImageMode === 'custom' ? 'selected' : ''}>Custom Image</option>
        </select>
        <button class="btn ghost-sm" onclick="uploadExportCardBgImage()">Browse Art...</button>
        <label class="setting-check-pill"><input type="checkbox" ${ep.bgGradient ? 'checked' : ''} onchange="updateProfileExportPref('bgGradient', this.checked)" /> Tint</label>
        <label class="setting-check-pill"><input type="checkbox" ${ep.transparentBg ? 'checked' : ''} onchange="updateProfileExportPref('transparentBg', this.checked)" /> Transparent</label>
      </div>
      ${ep.bgImageMode !== 'none' ? `
      <div style="display:flex; align-items:center; gap:8px; margin-top:6px;">
        <span style="font-size:11px; color:var(--dim); min-width:85px;">Backdrop Dim (${Math.round((ep.bgDim ?? 0.68) * 100)}%)</span>
        <input type="range" min="15" max="95" value="${Math.round((ep.bgDim ?? 0.68) * 100)}" style="flex:1;" oninput="updateProfileExportPref('bgDim', Number(this.value)/100, false)" />
      </div>` : ''}
    </div>

    <div>
      <div class="field-label" style="margin-bottom:5px;">Identity &amp; Progression Elements</div>
      <div class="setting-checks-grid">
        <label class="setting-check-pill"><input type="checkbox" ${ep.showBio ? 'checked' : ''} onchange="updateProfileExportPref('showBio', this.checked)" /> Bio</label>
        <label class="setting-check-pill"><input type="checkbox" ${ep.showMemberSince ? 'checked' : ''} onchange="updateProfileExportPref('showMemberSince', this.checked)" /> Member Since</label>
        <label class="setting-check-pill"><input type="checkbox" ${ep.showLevel ? 'checked' : ''} onchange="updateProfileExportPref('showLevel', this.checked)" /> Level</label>
        <label class="setting-check-pill"><input type="checkbox" ${ep.showXp ? 'checked' : ''} onchange="updateProfileExportPref('showXp', this.checked)" /> XP Progress</label>
        <label class="setting-check-pill"><input type="checkbox" ${ep.showStreaks ? 'checked' : ''} onchange="updateProfileExportPref('showStreaks', this.checked)" /> Streaks</label>
        <label class="setting-check-pill"><input type="checkbox" ${ep.showMilestones ? 'checked' : ''} onchange="updateProfileExportPref('showMilestones', this.checked)" /> Milestones</label>
      </div>
    </div>

    <div>
      <div class="field-label" style="margin-bottom:5px;">Visible Statistics (Auto-omits unavailable metrics)</div>
      <div class="setting-checks-grid">
        ${EXPORT_STAT_DEFS.map(st => `<label class="setting-check-pill"><input type="checkbox" ${visSet.has(st.id) ? 'checked' : ''} onchange="toggleExportStatKey('${st.id}')" /> ${esc(st.label)}</label>`).join('')}
      </div>
    </div>

    <div>
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:4px;">
        <span class="field-label">Featured Games (${(ep.featuredGameIds || []).length ? ep.featuredGameIds.length + ' selected' : 'Auto'})</span>
        <select class="select-input" style="width:110px;" onchange="updateProfileExportPref('maxFeaturedGames', Number(this.value), false)">
          <option value="2" ${Number(ep.maxFeaturedGames) === 2 ? 'selected' : ''}>Show 2</option>
          <option value="3" ${Number(ep.maxFeaturedGames) === 3 ? 'selected' : ''}>Show 3</option>
          <option value="4" ${Number(ep.maxFeaturedGames || 4) === 4 ? 'selected' : ''}>Show 4</option>
          <option value="6" ${Number(ep.maxFeaturedGames) === 6 ? 'selected' : ''}>Show 6</option>
        </select>
      </div>
      <select class="select-input" onchange="if(this.value){ toggleExportFeaturedGame(this.value); this.value=''; }">
        <option value="">+ Toggle featured game on card...</option>
        ${model.games.map(g => `<option value="${g.id}">${featSet.has(g.id) ? '✓ ' : ''}${esc(g.title)}</option>`).join('')}
      </select>
    </div>

    <div>
      <div class="field-label" style="margin-bottom:4px;">Showcased Achievements (${achPicks.length ? achPicks.length + ' selected' : 'Auto unlocked'})</div>
      ${model.allAchChoices.length ? `
      <select class="select-input" onchange="if(this.value){ const p=JSON.parse(decodeURIComponent(this.value)); toggleExportAchievementPick(p.g, p.t); this.value=''; }">
        <option value="">+ Pick unlocked/tracked achievements (max 6)...</option>
        ${model.allAchChoices.slice(0, 60).map(a => {
          const picked = achPicks.some(x => x.gameId === a.gameId && x.title === a.title);
          const payload = encodeURIComponent(JSON.stringify({ g: a.gameId, t: a.title }));
          return `<option value="${payload}">${picked ? '✓ ' : ''}${esc(a.gameTitle)}: ${esc(a.title)}</option>`;
        }).join('')}
      </select>` : '<span style="font-size:11.5px; color:var(--dim);">Track game achievements inside Game Details to pin favorites here.</span>'}
    </div>
  `;
}

async function exportProfilePng() {
  const cv = document.getElementById('profExportPreviewCanvas') || document.createElement('canvas');
  const ep = getProfileExportPrefs();
  await drawProfileExportCard(cv, Number(ep.resolutionScale || 2));
  const dataUrl = cv.toDataURL('image/png');
  const res = await fetch('/api/profile-export-png', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ pngBase64: dataUrl })
  });
  const out = await res.json();
  if (out.ok && out.path) showToast(`Exported PNG card to ${out.path}`);
  else if (!out.cancelled) showToast(out.error || 'Failed to export PNG.');
}

async function exportProfileHtml() {
  const ep = _exportPrefsDraft || getProfileExportPrefs();
  const res = await fetch('/api/profile-export', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ exportPrefs: ep })
  });
  const out = await res.json();
  if (out.ok && out.path) showToast(`Profile HTML exported to ${out.path}`);
}

/* 10. FULL GAMEPAD / CONTROLLER NAVIGATION (W3C Gamepad API) */
let gpLastMoveTs = 0;
let gpPrevButtons = {};
let gpFocusedEl = null;

async function updateGamepadMap(action, btnIndex) {
  const s = getSettings();
  const gm = Object.assign({}, s.gamepadMappings || {});
  gm[action] = btnIndex;
  await updateSetting('gamepadMappings', gm);
}

function refreshGamepadSettingsUI() {
  const s = getSettings();
  const sel = document.getElementById('setGamepadIndex');
  const stEl = document.getElementById('setGamepadStatus');
  const pads = (navigator.getGamepads ? Array.from(navigator.getGamepads()) : []).filter(Boolean);
  if (sel) {
    const curVal = String(s.gamepadDeviceIndex ?? -1);
    sel.innerHTML = `<option value="-1">Any Controller</option>` + pads.map(p => `<option value="${p.index}">[${p.index}] ${esc(p.id.slice(0, 32))}</option>`).join('');
    sel.value = curVal;
  }
  if (stEl) {
    stEl.textContent = pads.length ? `Connected: ${pads.map(p => p.id.split('(')[0].trim()).join(', ')}` : 'No controller currently connected — press any button on a plugged controller to activate.';
  }
  const gm = s.gamepadMappings || {};
  [['setGpConfirm', 'confirm', 0], ['setGpBack', 'back', 1], ['setGpPlay', 'play', 2], ['setGpSearch', 'search', 3]].forEach(([id, k, def]) => {
    const el = document.getElementById(id);
    if (el) el.value = String(gm[k] ?? def);
  });
}

function getGamepadNavCandidates() {
  const openBackdrops = Array.from(document.querySelectorAll('.modal-backdrop')).filter(b => getComputedStyle(b).display !== 'none');
  const scope = openBackdrops.length ? openBackdrops[openBackdrops.length - 1] : document.querySelector('.app-shell');
  if (!scope) return [];
  return Array.from(scope.querySelectorAll('.game-card, .home-hero-card, .home-ql-item, .rec-card, .adv-search-item, .nav-btn, button:not([disabled]), select, input'))
    .filter(el => {
      const r = el.getBoundingClientRect();
      return r.width > 6 && r.height > 6 && getComputedStyle(el).visibility !== 'hidden';
    });
}

function moveGamepadFocus(dx, dy) {
  const cands = getGamepadNavCandidates();
  if (!cands.length) return;
  if (!gpFocusedEl || !cands.includes(gpFocusedEl)) {
    setGamepadFocus(cands[0]);
    return;
  }
  const cr = gpFocusedEl.getBoundingClientRect();
  const cx = cr.left + cr.width / 2;
  const cy = cr.top + cr.height / 2;
  let best = null;
  let bestScore = Infinity;
  cands.forEach(el => {
    if (el === gpFocusedEl) return;
    const r = el.getBoundingClientRect();
    const ex = r.left + r.width / 2;
    const ey = r.top + r.height / 2;
    const vx = ex - cx;
    const vy = ey - cy;
    const dot = vx * dx + vy * dy;
    if (dot <= 8) return;
    const cross = Math.abs(vx * dy - vy * dx);
    const score = Math.hypot(vx, vy) + cross * 1.4;
    if (score < bestScore) { bestScore = score; best = el; }
  });
  if (best) setGamepadFocus(best);
}

function setGamepadFocus(el) {
  if (gpFocusedEl) gpFocusedEl.classList.remove('gp-focus');
  gpFocusedEl = el;
  if (el) {
    el.classList.add('gp-focus');
    el.scrollIntoView({ block: 'nearest', inline: 'nearest' });
  }
}

function handleGamepadButtonPress(btnIdx) {
  const gm = Object.assign({ confirm: 0, back: 1, play: 2, search: 3, prevTab: 4, nextTab: 5, menu: 9 }, getSettings().gamepadMappings || {});
  if (btnIdx === 12) moveGamepadFocus(0, -1);
  else if (btnIdx === 13) moveGamepadFocus(0, 1);
  else if (btnIdx === 14) moveGamepadFocus(-1, 0);
  else if (btnIdx === 15) moveGamepadFocus(1, 0);
  else if (btnIdx === gm.confirm) {
    if (gpFocusedEl) gpFocusedEl.click();
  } else if (btnIdx === gm.back) {
    document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape' }));
  } else if (btnIdx === gm.search) {
    openAdvancedSearch();
  } else if (btnIdx === gm.play) {
    if (selectedGameId) {
      const g = (appState.data.games || []).find(x => x.id === selectedGameId);
      if (g && g.launchPath && !g.exeMissing) launchGame(g.id);
    } else if (gpFocusedEl) {
      const oc = gpFocusedEl.getAttribute('onclick') || '';
      const m = oc.match(/'([a-f0-9-]{8,})'/i);
      if (m && m[1]) launchGame(m[1]);
    }
  } else if (btnIdx === gm.prevTab || btnIdx === gm.nextTab) {
    const views = [openHome, openLibrary, () => openStatistics('overview'), () => openTimeline(), openStorage, openProfile];
    const active = document.getElementById('homeView').classList.contains('open') ? 0
      : document.getElementById('statsView').classList.contains('open') ? 2
      : document.getElementById('timelineView').classList.contains('open') ? 3
      : document.getElementById('storageView').classList.contains('open') ? 4
      : document.getElementById('profileView').classList.contains('open') ? 5 : 1;
    const next = (active + (btnIdx === gm.nextTab ? 1 : views.length - 1)) % views.length;
    views[next]();
  }
}

let _gpLoopRunning = false;
let _gpRafId = 0;

function initGamepadNavigation() {
  function stopGpLoop() {
    if (_gpRafId) cancelAnimationFrame(_gpRafId);
    _gpRafId = 0;
    _gpLoopRunning = false;
  }

  function startGpLoop() {
    if (_gpLoopRunning || !navigator.getGamepads) return;
    _gpLoopRunning = true;
    _gpRafId = requestAnimationFrame(pollGamepad);
  }

  function pollGamepad() {
    const s = getSettings();
    const isPlayingGame = Boolean(appState.live && appState.live.activeGame);
    const pads = navigator.getGamepads ? Array.from(navigator.getGamepads()).filter(Boolean) : [];
    document.body.classList.toggle('gamepad-active', pads.length > 0 && !isPlayingGame && s.gamepadEnabled !== false);
    if (!pads.length || s.gamepadEnabled === false || isPlayingGame) {
      stopGpLoop();
      return;
    }
    _gpRafId = requestAnimationFrame(pollGamepad);
    if (document.hidden) return;

    const prefIdx = Number(s.gamepadDeviceIndex ?? -1);
    const pad = (prefIdx >= 0 && pads.find(p => p.index === prefIdx)) || pads[0];
    if (!pad) return;

    const now = performance.now();
    pad.buttons.forEach((btn, idx) => {
      const pressed = Boolean(btn && btn.pressed);
      const prev = gpPrevButtons[idx];
      if (pressed && !prev) handleGamepadButtonPress(idx);
      gpPrevButtons[idx] = pressed;
    });
    if (now - gpLastMoveTs > 175) {
      const axX = pad.axes[0] || 0;
      const axY = pad.axes[1] || 0;
      if (Math.abs(axX) > 0.55 || Math.abs(axY) > 0.55) {
        gpLastMoveTs = now;
        if (Math.abs(axX) > Math.abs(axY)) moveGamepadFocus(axX > 0 ? 1 : -1, 0);
        else moveGamepadFocus(0, axY > 0 ? 1 : -1);
      }
    }
    const rsY = pad.axes[3] || 0;
    if (Math.abs(rsY) > 0.25) {
      const openView = document.querySelector('.details-view.open, .timeline-page.open, .stats-page.open, .home-page.open, .settings-page.open, .storage-page.open, .profile-page.open, .center-scroll');
      if (openView) openView.scrollBy(0, rsY * 14);
    }
  }

  window.addEventListener('gamepadconnected', () => {
    document.body.classList.add('gamepad-active');
    refreshGamepadSettingsUI();
    startGpLoop();
  });
  window.addEventListener('gamepaddisconnected', () => {
    const pads = (navigator.getGamepads ? Array.from(navigator.getGamepads()) : []).filter(Boolean);
    document.body.classList.toggle('gamepad-active', pads.length > 0);
    if (!pads.length) {
      if (gpFocusedEl) { gpFocusedEl.classList.remove('gp-focus'); gpFocusedEl = null; }
      stopGpLoop();
    }
    refreshGamepadSettingsUI();
  });

  // Low-overhead wake-up probe (every 3s) for already-connected controllers
  setInterval(() => {
    if (document.hidden || _gpLoopRunning || !navigator.getGamepads) return;
    if (getSettings().gamepadEnabled === false || (appState.live && appState.live.activeGame)) return;
    const pads = Array.from(navigator.getGamepads()).filter(Boolean);
    if (pads.length) startGpLoop();
  }, 3000);
}

initGamepadNavigation();

// Keyboard Shortcuts (Ctrl+K advanced search, Ctrl+F search, Ctrl+A select all, Esc back/close, Alt+1..9 Quick Launch)
document.addEventListener('keydown', (e) => {
  const tag = (document.activeElement && document.activeElement.tagName || '').toUpperCase();
  const inInput = (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT');

  if ((e.ctrlKey && e.key.toLowerCase() === 'k') || (e.ctrlKey && e.shiftKey && e.key.toLowerCase() === 'f')) {
    e.preventDefault();
    openAdvancedSearch();
  } else if (document.getElementById('advSearchBackdrop').style.display === 'grid' && (e.key === 'ArrowDown' || e.key === 'ArrowUp' || e.key === 'Enter')) {
    const matches = getAdvancedSearchMatches();
    if (e.key === 'ArrowDown') { e.preventDefault(); advSearchIndex = Math.min(Math.max(0, matches.length - 1), advSearchIndex + 1); renderAdvancedSearchResults(); }
    else if (e.key === 'ArrowUp') { e.preventDefault(); advSearchIndex = Math.max(0, advSearchIndex - 1); renderAdvancedSearchResults(); }
    else if (e.key === 'Enter' && matches[advSearchIndex]) {
      e.preventDefault();
      const targetId = matches[advSearchIndex].id;
      closeAdvancedSearch();
      if (e.altKey) launchGame(targetId);
      else openGameDetails(targetId);
    }
  } else if (e.ctrlKey && e.key.toLowerCase() === 'f') {
    e.preventDefault();
    openLibrary();
    document.getElementById('searchBox').focus();
  } else if (e.ctrlKey && e.key.toLowerCase() === 'z' && !inInput) {
    e.preventDefault();
    undoLastAction();
  } else if (e.ctrlKey && e.key.toLowerCase() === 'a' && !inInput) {
    const libVisible = document.getElementById('libraryView').style.display !== 'none';
    if (libVisible && lastFilteredIds.length) {
      e.preventDefault();
      lastFilteredIds.forEach(id => selectedIds.add(id));
      renderFromCache();
    }
  } else if (e.key === 'Escape') {
    closePopovers();
    if (document.getElementById('shotLightboxBackdrop').style.display === 'grid') document.getElementById('shotLightboxBackdrop').style.display = 'none';
    else if (document.getElementById('advSearchBackdrop').style.display === 'grid') closeAdvancedSearch();
    else if (document.getElementById('smartColBackdrop').style.display === 'grid') closeSmartCollectionModal();
    else if (document.getElementById('profExportBackdrop').style.display === 'grid') closeProfileExportModal();
    else if (document.getElementById('notifBackdrop').style.display === 'grid') closeNotificationsModal();
    else if (document.getElementById('homeCustomizeBackdrop').style.display === 'grid') closeHomeCustomizeModal();
    else if (document.getElementById('homePickerBackdrop').style.display === 'grid') closeHomePickerModal();
    else if (document.getElementById('sessionDetailBackdrop').style.display === 'grid') document.getElementById('sessionDetailBackdrop').style.display = 'none';
    else if (document.getElementById('metaSearchBackdrop').style.display === 'grid') closeMetadataSearchModal();
    else if (document.getElementById('artworkBackdrop').style.display === 'grid') closeArtworkModal();
    else if (document.getElementById('modalBackdrop').style.display === 'grid') closeModal();
    else if (document.getElementById('deleteBackdrop').style.display === 'grid') closeDeleteModal();
    else if (document.getElementById('linkBackdrop').style.display === 'grid') closeLinkModal();
    else if (document.getElementById('vaultBackdrop').style.display === 'grid') document.getElementById('vaultBackdrop').style.display = 'none';
    else if (document.getElementById('scanBackdrop').style.display === 'grid') document.getElementById('scanBackdrop').style.display = 'none';
    else if (document.getElementById('dupBackdrop').style.display === 'grid') document.getElementById('dupBackdrop').style.display = 'none';
    else if (selectedIds.size > 0 || selectModeActive) clearSelection();
    else if (document.getElementById('storageView').classList.contains('open')) openHome();
    else if (document.getElementById('profileView').classList.contains('open')) openHome();
    else if (document.getElementById('statsView').classList.contains('open')) closeStatistics();
    else if (document.getElementById('timelineView').classList.contains('open')) closeTimeline();
    else if (document.getElementById('settingsView').classList.contains('open')) closeSettings();
    else if (selectedGameId) closeGameDetails();
  } else if (e.altKey && e.key >= '1' && e.key <= '9' && getSettings().quickShortcuts) {
    const idx = parseInt(e.key, 10) - 1;
    const allById = {};
    (appState.data.games || []).forEach(g => { allById[g.id] = g; });
    const qlOrder = (appState.data.quickLaunch || []).map(id => allById[id]).filter(g => g && g.launchPath && !g.exeMissing);
    const targets = qlOrder.length
      ? qlOrder
      : (appState.data.games || []).filter(g => (g.collections || []).includes('Favorites') && g.launchPath && !g.exeMissing);
    if (targets[idx]) {
      e.preventDefault();
      launchGame(targets[idx].id);
    }
  }
});

refresh(true);
document.addEventListener('visibilitychange', () => {
  if (!document.hidden) refresh(true);
});
setInterval(() => { refresh(false); }, 3000);
</script>
</body>
</html>
"""

# ==========================================
# 7. LOCAL HTTP SERVER & NATIVE WINDOW
# ==========================================
def _fmt_hms_py(sec):
    sec = max(0, int(sec or 0))
    h = sec // 3600
    m = (sec % 3600) // 60
    s = sec % 60
    return f"{h:02d}:{m:02d}:{s:02d}"

def _fmt_human_py(sec):
    sec = max(0, int(sec or 0))
    h = sec // 3600
    m = (sec % 3600) // 60
    if h > 0:
        return f"{h}h {m}m"
    if m > 0:
        return f"{m}m"
    return f"{sec}s"

def _safe_share_img(url):
    u = (url or "").strip()
    if not u:
        return ""
    if u.startswith("http://") or u.startswith("https://"):
        return u
    if u.startswith("/assets/"):
        fpath = os.path.join(ASSETS_DIR, os.path.basename(u))
        if os.path.isfile(fpath) and os.path.getsize(fpath) <= 450 * 1024:
            try:
                ctype, _ = mimetypes.guess_type(fpath)
                with open(fpath, "rb") as f:
                    b64 = base64.b64encode(f.read()).decode("ascii")
                return f"data:{ctype or 'image/png'};base64,{b64}"
            except Exception:
                return ""
    return ""

def generate_wrapped_html(data, target_year=None):
    """Build a standalone, privacy-safe annual My Wrapped HTML recap from real recorded sessions."""
    e = html.escape
    try:
        year = int(target_year) if target_year else datetime.now().year
    except (TypeError, ValueError):
        year = datetime.now().year
    games = {g.get("id"): g for g in (data.get("games") or []) if g.get("id")}
    sessions = []
    for s in _sanitize_sessions_list(data.get("sessions") or []):
        dt = _parse_iso_dt(s.get("startTime"))
        if not dt:
            continue
        local_dt = dt.astimezone()
        if local_dt.year == year:
            sessions.append((s, local_dt))

    total_sec = sum(s["durationSeconds"] for s, _ in sessions)
    total_sessions = len(sessions)
    avg_sec = round(total_sec / total_sessions) if total_sessions else 0
    longest_sec = max((s["durationSeconds"] for s, _ in sessions), default=0)

    per_game = {}
    per_month = {m: 0 for m in range(1, 13)}
    per_weekday = {w: 0 for w in range(7)}
    active_days = set()
    for s, ldt in sessions:
        gid = s["gameId"]
        per_game[gid] = per_game.get(gid, 0) + s["durationSeconds"]
        per_month[ldt.month] += s["durationSeconds"]
        per_weekday[ldt.weekday()] += s["durationSeconds"]
        active_days.add(ldt.date().isoformat())

    ranked = sorted(per_game.items(), key=lambda kv: kv[1], reverse=True)
    month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    wd_names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    best_m = max(per_month.items(), key=lambda kv: kv[1])[0] if total_sec else None
    best_wd = max(per_weekday.items(), key=lambda kv: kv[1])[0] if total_sec else None

    def _fmt(sec):
        sec = int(sec or 0)
        h, m = divmod(sec // 60, 60)
        return f"{h}h {m}m" if h else (f"{m}m" if m else f"{sec}s")

    top_rows = ""
    for idx, (gid, sec) in enumerate(ranked[:5], 1):
        g = games.get(gid, {})
        pct = round((sec / total_sec) * 100, 1) if total_sec else 0
        top_rows += (
            f'<div style="display:flex;justify-content:space-between;align-items:center;'
            f'padding:10px 12px;border-bottom:1px solid #262933;">'
            f'<div><strong>#{idx} {e(g.get("title", "Unknown Game"))}</strong></div>'
            f'<div style="color:#a5b4fc;font-weight:600;">{_fmt(sec)} ({pct}%)</div></div>'
        )
    if not top_rows:
        top_rows = '<div style="padding:12px;color:#94a3b8;">No recorded gaming sessions for this year yet.</div>'

    max_m = max(per_month.values(), default=1) or 1
    month_bars = ""
    for m_idx in range(1, 13):
        val = per_month[m_idx]
        pct = round((val / max_m) * 100) if val else 0
        month_bars += (
            f'<div style="flex:1;display:flex;flex-direction:column;align-items:center;gap:6px;">'
            f'<div style="height:88px;width:100%;display:flex;align-items:flex-end;">'
            f'<div style="width:100%;height:{pct}%;background:#5e6ad2;border-radius:3px 3px 0 0;" '
            f'title="{month_names[m_idx - 1]}: {_fmt(val)}"></div></div>'
            f'<span style="font-size:11px;color:#94a3b8;">{month_names[m_idx - 1]}</span></div>'
        )

    return f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>ChronoPlay {year} Wrapped</title>
<style>
  body{{margin:0;padding:28px;background:#0e1015;color:#e2e8f0;font-family:"Segoe UI",system-ui,sans-serif;}}
  .wrap{{max-width:860px;margin:0 auto;background:#151821;border:1px solid #262933;border-radius:8px;padding:24px;}}
  h1{{margin:0 0 6px;font-size:24px;color:#f8fafc;}}
  .sub{{color:#94a3b8;font-size:13px;margin-bottom:20px;}}
  .kpis{{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin-bottom:18px;}}
  .kpi{{background:#1b1f2a;border:1px solid #262933;border-radius:6px;padding:12px;}}
  .k-l{{font-size:11px;color:#94a3b8;text-transform:uppercase;}}
  .k-v{{font-size:20px;font-weight:700;color:#f8fafc;margin-top:4px;}}
  .panel{{background:#1b1f2a;border:1px solid #262933;border-radius:6px;padding:14px;margin-bottom:14px;}}
  h3{{margin:0 0 10px;font-size:13px;text-transform:uppercase;letter-spacing:.04em;color:#94a3b8;}}
</style></head>
<body><div class="wrap">
  <h1>ChronoPlay {year} Wrapped</h1>
  <div class="sub">Annual gaming summary from locally recorded sessions &middot; Generated {e(datetime.now().strftime("%Y-%m-%d %H:%M"))}</div>
  <div class="kpis">
    <div class="kpi"><div class="k-l">Annual Playtime</div><div class="k-v">{_fmt(total_sec)}</div></div>
    <div class="kpi"><div class="k-l">Games Played</div><div class="k-v">{len(per_game)}</div></div>
    <div class="kpi"><div class="k-l">Sessions</div><div class="k-v">{total_sessions}</div></div>
    <div class="kpi"><div class="k-l">Active Days</div><div class="k-v">{len(active_days)}</div></div>
  </div>
  <div class="kpis">
    <div class="kpi"><div class="k-l">Avg Session</div><div class="k-v">{_fmt(avg_sec)}</div></div>
    <div class="kpi"><div class="k-l">Longest Session</div><div class="k-v">{_fmt(longest_sec)}</div></div>
    <div class="kpi"><div class="k-l">Top Month</div><div class="k-v">{month_names[best_m - 1] if best_m else "—"}</div></div>
    <div class="kpi"><div class="k-l">Top Day</div><div class="k-v">{wd_names[best_wd] if best_wd is not None else "—"}</div></div>
  </div>
  <div class="panel"><h3>Top 5 Games of {year}</h3>{top_rows}</div>
  <div class="panel"><h3>Monthly Activity ({year})</h3><div style="display:flex;gap:8px;align-items:flex-end;">{month_bars}</div></div>
</div></body></html>"""


def generate_shareable_stats_html(data):
    """Build a self-contained, privacy-safe HTML stats showcase for sharing."""
    games = data.get("games") or []
    sessions = data.get("sessions") or []
    theme = data.get("theme", "indigo")
    settings = data.get("settings") or {}
    accent = (settings.get("accentColor") or "").strip() or (
        "#2563eb" if theme in ("iphone", "dimlight") else
        "#3b82f6" if theme == "dark" else
        "#f472b6" if theme == "cyberpunk" else
        "#34d399" if theme == "emerald" else
        "#fbbf24" if theme == "amber" else
        "#38bdf8" if theme == "transparent" else
        "#5e6ad2"
    )
    light_mode = theme in ("iphone", "dimlight")

    icon_data_uri = _get_app_icon_data_uri()

    sess_counts = {}
    latest_ts = {}
    for s in sessions:
        gid = s.get("gameId")
        if not gid:
            continue
        sess_counts[gid] = sess_counts.get(gid, 0) + 1
        ts_str = s.get("endTime") or s.get("startTime") or ""
        if ts_str > latest_ts.get(gid, ""):
            latest_ts[gid] = ts_str

    total_sec = sum(int(g.get("totalSeconds") or 0) for g in games)
    total_sessions = len(sessions)
    avg_sess = int(total_sec / total_sessions) if total_sessions else 0
    total_ach = sum(len(g.get("achievements") or []) for g in games)
    unlocked_ach = sum(sum(1 for a in (g.get("achievements") or []) if a.get("unlocked")) for g in games)

    enriched = []
    genre_totals = {}
    for g in games:
        sec = int(g.get("totalSeconds") or 0)
        sc = sess_counts.get(g.get("id"), 0)
        lp = latest_ts.get(g.get("id")) or g.get("lastPlayed") or ""
        img = _safe_share_img(g.get("logoUrl")) or _safe_share_img(g.get("iconUrl"))
        banner = _safe_share_img(g.get("bannerUrl")) or img
        enriched.append({
            "id": g.get("id", ""),
            "title": g.get("title", "Unknown Game"),
            "genre": g.get("genre", "") or "PC Game",
            "seconds": sec,
            "sessions": sc,
            "lastPlayed": lp[:10] if lp else "Unplayed",
            "img": img,
            "banner": banner,
            "achTotal": len(g.get("achievements") or []),
            "achDone": sum(1 for a in (g.get("achievements") or []) if a.get("unlocked")),
        })
        for gn in [x.strip() for x in (g.get("genre") or "").split(",") if x.strip()]:
            genre_totals[gn] = genre_totals.get(gn, 0) + max(sec, 1)

    enriched.sort(key=lambda x: (x["seconds"], x["sessions"]), reverse=True)
    top_game = enriched[0] if enriched and enriched[0]["seconds"] > 0 else (enriched[0] if enriched else None)
    top_genres = sorted(genre_totals.items(), key=lambda kv: kv[1], reverse=True)[:5]
    max_genre_val = max((v for _, v in top_genres), default=1)

    # Weekly bar data (last 7 UTC/local calendar dates)
    from datetime import timedelta
    today_d = datetime.now().date()
    days = []
    for offset in range(6, -1, -1):
        d_obj = today_d - timedelta(days=offset)
        d_iso = d_obj.isoformat()
        day_sec = 0
        for s in sessions:
            st = (s.get("startTime") or "")[:10]
            if st == d_iso:
                day_sec += int(s.get("durationSeconds") or 0)
        days.append((d_obj.strftime("%a"), day_sec))
    max_day = max((x[1] for x in days), default=1) or 1

    game_lookup = {g["id"]: g["title"] for g in enriched}
    generated_at = datetime.now().strftime("%b %d, %Y at %H:%M")

    # Build HTML fragments safely with html.escape
    e = html.escape
    top_hero_html = ""
    if top_game:
        bg_style = f"background-image:url('{e(top_game['banner'])}');" if top_game["banner"] else ""
        top_hero_html = f"""
        <section class="hero-card">
          <div class="hero-bg" style="{bg_style}"></div>
          <div class="hero-grad"></div>
          <div class="hero-inner">
            <span class="pill">#1 MOST PLAYED</span>
            <h2>{e(top_game['title'])}</h2>
            <p class="hero-meta">{e(top_game['genre'])} &bull; <strong>{_fmt_human_py(top_game['seconds'])}</strong> played &bull; {top_game['sessions']} session(s)</p>
          </div>
        </section>"""

    week_bars_html = "".join(
        f"""<div class="bar-col">
          <div class="bar-val">{_fmt_human_py(sec) if sec > 0 else ''}</div>
          <div class="bar" style="height:{max(8, round((sec / max_day) * 100)) if sec > 0 else 6}%"></div>
          <div class="bar-lbl">{e(lbl)}</div>
        </div>"""
        for lbl, sec in days
    )

    genres_html = "".join(
        f"""<div class="genre-row">
          <div class="genre-top"><span>{e(gn)}</span><span>{round((val / sum(v for _, v in top_genres)) * 100)}%</span></div>
          <div class="genre-track"><div class="genre-fill" style="width:{max(6, round((val / max_genre_val) * 100))}%"></div></div>
        </div>"""
        for gn, val in top_genres
    ) if top_genres else '<p class="muted">Play or categorize games to see your top genres.</p>'

    cards_html = "".join(
        f"""<div class="g-card">
          {f'<img class="g-cover" src="{e(g["img"])}" alt="{e(g["title"])}" />' if g["img"] else f'<div class="g-cover fallback">{e(g["title"][:2].upper())}</div>'}
          <div class="g-body">
            <div class="g-title" title="{e(g['title'])}">{e(g['title'])}</div>
            <div class="g-sub">{e(g['genre'])}</div>
            <div class="g-foot">
              <span class="time-pill">{_fmt_human_py(g['seconds'])}</span>
              <span class="muted-sm">{g['sessions']} sess{f" &bull; {g['achDone']}/{g['achTotal']} ach" if g['achTotal'] else ""}</span>
            </div>
          </div>
        </div>"""
        for g in enriched[:24]
    ) if enriched else '<p class="muted">No games recorded yet.</p>'

    recent_html = "".join(
        f"""<div class="sess-row">
          <div>
            <strong>{e(game_lookup.get(s.get('gameId', ''), 'Game'))}</strong>
            <span class="muted-sm">{e((s.get('startTime') or '')[:16].replace('T', ' '))}</span>
          </div>
          <span class="sess-dur">+{_fmt_hms_py(s.get('durationSeconds', 0))}</span>
        </div>"""
        for s in sessions[:10]
    ) if sessions else '<p class="muted">No completed sessions yet.</p>'

    bg_css = "#dce2ed" if light_mode else "#090b14"
    card_css = "rgba(255,255,255,0.78)" if light_mode else "rgba(22, 24, 40, 0.72)"
    border_css = "rgba(15,23,42,0.12)" if light_mode else "rgba(255,255,255,0.11)"
    text_css = "#0f172a" if light_mode else "#f8fafc"
    muted_css = "#475569" if light_mode else "#94a3b8"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>ChronoPlay Gaming Stats</title>
{f'<link rel="icon" type="image/png" href="{icon_data_uri}" />' if icon_data_uri else ''}
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    font-family: "SF Pro Display", "Segoe UI Variable Text", -apple-system, BlinkMacSystemFont, sans-serif;
    background: radial-gradient(circle at 15% 10%, {accent}28 0%, {bg_css} 60%);
    background-color: {bg_css}; color: {text_css}; min-height: 100vh; padding: 32px 20px;
  }}
  .wrap {{ max-width: 1040px; margin: 0 auto; display: flex; flex-direction: column; gap: 20px; }}
  .head {{
    display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 14px;
    padding: 18px 22px; border-radius: 18px; background: {card_css}; border: 1px solid {border_css};
    backdrop-filter: blur(18px);
  }}
  .brand {{ display: flex; align-items: center; gap: 12px; }}
  .brand img {{ width: 40px; height: 40px; border-radius: 11px; }}
  .brand h1 {{ font-size: 20px; letter-spacing: -0.02em; }}
  .brand p {{ font-size: 12px; color: {muted_css}; margin-top: 2px; }}
  .badge-date {{ font-size: 12px; color: {muted_css}; padding: 6px 12px; border-radius: 999px; border: 1px solid {border_css}; }}
  .kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 12px; }}
  .kpi {{
    padding: 16px 18px; border-radius: 16px; background: {card_css}; border: 1px solid {border_css};
  }}
  .kpi-l {{ font-size: 11px; text-transform: uppercase; letter-spacing: 0.05em; color: {muted_css}; font-weight: 600; }}
  .kpi-v {{ font-size: 24px; font-weight: 700; margin-top: 4px; color: {accent}; }}
  .hero-card {{
    position: relative; border-radius: 20px; overflow: hidden; min-height: 210px;
    border: 1px solid {border_css}; display: flex; align-items: flex-end; padding: 24px;
    background: linear-gradient(135deg, #1b1934, #0f172a);
  }}
  .hero-bg {{ position: absolute; inset: 0; background-size: cover; background-position: center 22%; opacity: 0.85; }}
  .hero-grad {{ position: absolute; inset: 0; background: linear-gradient(180deg, rgba(8,10,20,0.08), rgba(8,10,20,0.88)); }}
  .hero-inner {{ position: relative; z-index: 2; color: #fff; }}
  .hero-inner h2 {{ font-size: 26px; margin-top: 8px; letter-spacing: -0.02em; }}
  .hero-meta {{ font-size: 13.5px; color: #cbd5e1; margin-top: 4px; }}
  .pill {{
    display: inline-block; font-size: 10.5px; font-weight: 700; letter-spacing: 0.06em;
    padding: 4px 10px; border-radius: 999px; background: {accent}; color: #fff;
  }}
  .two-col {{ display: grid; grid-template-columns: 1.15fr 1fr; gap: 14px; }}
  @media (max-width: 760px) {{ .two-col {{ grid-template-columns: 1fr; }} }}
  .panel {{
    padding: 18px; border-radius: 16px; background: {card_css}; border: 1px solid {border_css};
    display: flex; flex-direction: column; gap: 12px;
  }}
  .panel h3 {{ font-size: 13px; text-transform: uppercase; letter-spacing: 0.05em; color: {muted_css}; }}
  .chart {{ display: flex; align-items: flex-end; gap: 10px; height: 130px; padding-top: 12px; }}
  .bar-col {{ flex: 1; height: 100%; display: flex; flex-direction: column; align-items: center; justify-content: flex-end; gap: 5px; }}
  .bar {{ width: 100%; max-width: 34px; border-radius: 7px 7px 3px 3px; background: linear-gradient(180deg, {accent}, #a855f7); min-height: 6px; }}
  .bar-val {{ font-size: 10px; color: {muted_css}; }}
  .bar-lbl {{ font-size: 11px; color: {muted_css}; font-weight: 600; }}
  .genre-row {{ display: flex; flex-direction: column; gap: 5px; }}
  .genre-top {{ display: flex; justify-content: space-between; font-size: 12.5px; font-weight: 600; }}
  .genre-track {{ height: 7px; border-radius: 999px; background: rgba(148,163,184,0.2); overflow: hidden; }}
  .genre-fill {{ height: 100%; border-radius: 999px; background: {accent}; }}
  .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: 12px; }}
  .g-card {{
    border-radius: 14px; overflow: hidden; background: {card_css}; border: 1px solid {border_css};
    display: flex; flex-direction: column;
  }}
  .g-cover {{ width: 100%; aspect-ratio: 16 / 9; object-fit: cover; display: block; }}
  .g-cover.fallback {{
    display: grid; place-items: center; font-size: 26px; font-weight: 800; color: #fff;
    background: linear-gradient(135deg, {accent}, #1e293b);
  }}
  .g-body {{ padding: 11px 13px; display: flex; flex-direction: column; gap: 5px; }}
  .g-title {{ font-size: 14px; font-weight: 650; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
  .g-sub {{ font-size: 11.5px; color: {muted_css}; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
  .g-foot {{ display: flex; justify-content: space-between; align-items: center; margin-top: 4px; }}
  .time-pill {{ font-size: 11.5px; font-weight: 700; color: {accent}; }}
  .sess-row {{
    display: flex; justify-content: space-between; align-items: center; gap: 10px;
    padding: 8px 11px; border-radius: 10px; border: 1px solid {border_css}; font-size: 12.5px;
  }}
  .sess-row div {{ display: flex; flex-direction: column; gap: 2px; min-width: 0; }}
  .sess-dur {{ font-family: ui-monospace, monospace; font-weight: 700; color: #10b981; font-size: 12px; flex-shrink: 0; }}
  .muted {{ font-size: 12.5px; color: {muted_css}; }}
  .muted-sm {{ font-size: 11px; color: {muted_css}; }}
  footer {{ text-align: center; font-size: 11.5px; color: {muted_css}; padding: 10px 0 4px; }}
  footer a {{ color: {accent}; text-decoration: none; font-weight: 600; }}
</style>
</head>
<body>
<div class="wrap">
  <header class="head">
    <div class="brand">
      {f'<img src="{icon_data_uri}" alt="ChronoPlay" />' if icon_data_uri else ''}
      <div>
        <h1>ChronoPlay Gaming Stats</h1>
        <p>Portable PC Playtime &amp; Library Snapshot</p>
      </div>
    </div>
    <span class="badge-date">Exported {e(generated_at)}</span>
  </header>

  <section class="kpis">
    <div class="kpi"><div class="kpi-l">Total Playtime</div><div class="kpi-v">{round(total_sec / 3600, 1)}h</div></div>
    <div class="kpi"><div class="kpi-l">Games Owned</div><div class="kpi-v">{len(games)}</div></div>
    <div class="kpi"><div class="kpi-l">Sessions Logged</div><div class="kpi-v">{total_sessions}</div></div>
    <div class="kpi"><div class="kpi-l">Avg Session</div><div class="kpi-v">{_fmt_human_py(avg_sess) if avg_sess else '0m'}</div></div>
    <div class="kpi"><div class="kpi-l">Achievements</div><div class="kpi-v">{unlocked_ach}/{total_ach}</div></div>
  </section>

  {top_hero_html}

  <div class="two-col">
    <section class="panel">
      <h3>Weekly Activity (Last 7 Days)</h3>
      <div class="chart">{week_bars_html}</div>
    </section>
    <section class="panel">
      <h3>Top Genres</h3>
      {genres_html}
    </section>
  </div>

  <section class="panel">
    <h3>Library Showcase ({len(enriched)} Games)</h3>
    <div class="grid">{cards_html}</div>
  </section>

  <section class="panel">
    <h3>Recent Sessions</h3>
    {recent_html}
  </section>

  <footer>
    Generated with <a href="https://github.com/KingPlutoRequiem" target="_blank" rel="noopener">ChronoPlay PC</a> &bull; Made by KingPlutoRequiem
  </footer>
</div>
</body>
</html>"""


def _compute_py_xp_and_streaks(data, settings):
    games = data.get("games") or []
    sessions = _sanitize_sessions_list(data.get("sessions") or [])
    xp_enabled = settings.get("xpEnabled", True) is not False
    xp_rate = float(settings.get("xpPerMinute", 1.0) or 1.0)
    base_xp = float(settings.get("levelBaseXp", 100) or 100)
    streak_min_sec = max(60, int(settings.get("streakMinMinutes", 5) or 5) * 60)

    day_secs = {}
    total_xp = 0
    for s in sessions:
        dur = int(s.get("durationSeconds") or 0)
        if xp_enabled and dur > 0:
            total_xp += max(0, round((dur / 60.0) * xp_rate))
        dt = _parse_iso_dt(s.get("startTime"))
        if dt:
            dk = dt.astimezone().strftime("%Y-%m-%d")
            day_secs[dk] = day_secs.get(dk, 0) + dur

    level = 1
    rem = total_xp
    step_req = max(10, round(base_xp * (level ** 1.25)))
    while rem >= step_req and level < 999:
        rem -= step_req
        level += 1
        step_req = max(10, round(base_xp * (level ** 1.25)))
    xp_pct = min(100, round((rem / max(1, step_req)) * 100))

    active_days = sorted(k for k, v in day_secs.items() if v >= streak_min_sec)
    active_set = set(active_days)
    longest = 0
    cur_run = 0
    prev_dt = None
    for dk in active_days:
        d_obj = datetime.strptime(dk, "%Y-%m-%d").date()
        if prev_dt and (d_obj - prev_dt).days == 1:
            cur_run += 1
        else:
            cur_run = 1
        prev_dt = d_obj
        if cur_run > longest:
            longest = cur_run

    today_d = datetime.now().date()
    yest_d = today_d - timedelta(days=1)
    current = 0
    cursor = today_d if today_d.strftime("%Y-%m-%d") in active_set else (yest_d if yest_d.strftime("%Y-%m-%d") in active_set else None)
    while cursor and cursor.strftime("%Y-%m-%d") in active_set:
        current += 1
        cursor -= timedelta(days=1)

    total_sec = sum(max(int(g.get("totalSeconds") or 0), sum(int(s.get("durationSeconds") or 0) for s in sessions if s.get("gameId") == g.get("id"))) for g in games)
    return {
        "xpEnabled": xp_enabled,
        "level": level,
        "totalXp": total_xp,
        "xpInLevel": rem,
        "xpForNext": step_req,
        "xpPct": xp_pct,
        "currentStreak": current,
        "longestStreak": longest,
        "totalSeconds": total_sec,
        "totalSessions": len(sessions),
        "playedGames": sum(1 for g in games if (g.get("totalSeconds") or 0) > 0),
    }


def generate_profile_card_html(data, ep_override=None):
    """Build a polished standalone HTML Gamer Identity Card using real profile, game, XP, and achievement data."""
    e = html.escape
    settings = data.get("settings") or {}
    prof = data.get("profile") or {}
    ep = _normalize_export_prefs(ep_override if isinstance(ep_override, dict) else prof.get("exportPrefs"))
    games = data.get("games") or []
    by_id = {g.get("id"): g for g in games if g.get("id")}
    st = _compute_py_xp_and_streaks(data, settings)

    accent = (ep.get("accentColor") or settings.get("accentColor") or "#5e6ad2").strip() or "#5e6ad2"
    card_bg = "transparent" if ep.get("transparentBg") else (ep.get("cardBg") or "#0d0f17")
    pname = (prof.get("name") or "Player").strip()
    pbio = (prof.get("bio") or "").strip() if ep.get("showBio") else ""
    member_since = (prof.get("createdAt") or _derive_member_since(data)) if ep.get("showMemberSince") else ""

    av_uri = _safe_share_img(prof.get("avatarUrl") or "")
    av_size = {"sm": 64, "md": 84, "lg": 108}.get(ep.get("avatarSize", "md"), 84)

    total_ach = sum(len(g.get("achievements") or []) for g in games)
    unlocked_ach = sum(sum(1 for a in (g.get("achievements") or []) if a.get("unlocked")) for g in games)
    ach_pct = round((unlocked_ach / total_ach) * 100) if total_ach else None
    completed_count = sum(1 for g in games if g.get("status") == "Completed")
    has_status_tracking = any(g.get("status") and g.get("status") != "Unset" for g in games)

    vis = set(ep.get("visibleStats") or [])
    stat_cards = []
    if "totalPlaytime" in vis and st["totalSeconds"] > 0:
        stat_cards.append(("Total Playtime", f"{round(st['totalSeconds'] / 3600, 1)}h"))
    if "gamesOwned" in vis:
        stat_cards.append(("Games Owned", str(len(games))))
    if "gamesPlayed" in vis and games:
        stat_cards.append(("Games Played", str(st["playedGames"])))
    if "gamesCompleted" in vis and (completed_count > 0 or has_status_tracking):
        stat_cards.append(("Completed", str(completed_count)))
    if "achievementsUnlocked" in vis and total_ach > 0:
        stat_cards.append(("Achievements", f"{unlocked_ach} / {total_ach}"))
    if "achievementPct" in vis and ach_pct is not None:
        stat_cards.append(("Completion", f"{ach_pct}%"))
    if "currentStreak" in vis and ep.get("showStreaks", True):
        stat_cards.append(("Current Streak", f"{st['currentStreak']}d"))
    if "longestStreak" in vis and ep.get("showStreaks", True):
        stat_cards.append(("Longest Streak", f"{st['longestStreak']}d"))
    if "totalSessions" in vis and st["totalSessions"] > 0:
        stat_cards.append(("Sessions", str(st["totalSessions"])))

    feat_ids = ep.get("featuredGameIds") or prof.get("showcaseGames") or []
    feat_games = [by_id[gid] for gid in feat_ids if gid in by_id]
    if not feat_games:
        feat_games = [g for g in games if "Favorites" in (g.get("collections") or [])] or sorted(games, key=lambda x: int(x.get("totalSeconds") or 0), reverse=True)
    feat_games = feat_games[:ep.get("maxFeaturedGames", 4)]

    # Selected achievements (or top unlocked)
    picks = []
    for p in (ep.get("selectedAchievements") or []):
        g = by_id.get(p.get("gameId"))
        if g:
            a = next((x for x in (g.get("achievements") or []) if x.get("title") == p.get("title")), None)
            if a:
                picks.append((g.get("title", ""), a.get("title", ""), bool(a.get("unlocked"))))
    if not picks:
        for g in games:
            for a in (g.get("achievements") or []):
                if a.get("unlocked") and a.get("title"):
                    picks.append((g.get("title", ""), a["title"], True))
                    if len(picks) >= 4:
                        break
            if len(picks) >= 4:
                break

    stats_html = "".join(
        f'<div class="stat"><div class="sl">{e(lbl)}</div><div class="sv">{e(val)}</div></div>'
        for lbl, val in stat_cards
    )
    games_html = "".join(
        (lambda cov, secs, ach_l: (
            f'<div class="g-item">{cov}<div class="gm"><div class="gt">{e(g.get("title",""))}</div>'
            f'<div class="gs">{_fmt_human_py(secs) if secs else "Unplayed"}'
            + (f' &bull; {sum(1 for a in ach_l if a.get("unlocked"))}/{len(ach_l)} ach' if ach_l else '')
            + '</div></div></div>'
        ))(
            f'<img class="gc" src="{_safe_share_img(g.get("logoUrl") or g.get("iconUrl") or "")}" />' if _safe_share_img(g.get("logoUrl") or g.get("iconUrl") or "") else f'<div class="gc fb">{e((g.get("title") or "G")[:2].upper())}</div>',
            int(g.get("totalSeconds") or 0),
            g.get("achievements") or [],
        )
        for g in feat_games
    )
    ach_html = "".join(
        f'<div class="ach-pill"><span class="ach-ic">&#9733;</span><div><div class="at">{e(atitle)}</div><div class="ag">{e(gtitle)}</div></div></div>'
        for gtitle, atitle, _ in picks[:6]
    )

    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(pname)} — ChronoPlay Profile Card</title>
<style>
  *{{box-sizing:border-box;margin:0;padding:0}}
  body{{background:#07080d;color:#e5e7eb;font-family:"Segoe UI Variable Text","Segoe UI",system-ui,sans-serif;padding:28px;display:grid;place-items:center;min-height:100vh}}
  .card{{width:100%;max-width:980px;background:{card_bg};border:1px solid rgba(255,255,255,0.12);border-radius:12px;padding:28px;display:flex;flex-direction:column;gap:22px}}
  .head{{display:flex;gap:18px;align-items:center;flex-wrap:wrap;border-bottom:1px solid rgba(255,255,255,0.09);padding-bottom:18px}}
  .av{{width:{av_size}px;height:{av_size}px;border-radius:10px;object-fit:cover;border:1px solid rgba(255,255,255,0.2);background:rgba(255,255,255,0.06);display:grid;place-items:center;font-weight:700;font-size:24px;color:#fff}}
  .id{{flex:1;min-width:220px}}
  .name-row{{display:flex;align-items:center;gap:10px;flex-wrap:wrap}}
  h1{{font-size:24px;color:#fff;letter-spacing:-0.02em}}
  .lvl{{padding:3px 10px;border-radius:6px;font-size:12px;font-weight:700;background:rgba(255,255,255,0.08);border:1px solid {accent};color:{accent}}}
  .bio{{font-size:13px;color:#9ca3af;margin-top:5px;line-height:1.45}}
  .meta{{font-size:11.5px;color:#6b7280;margin-top:5px}}
  .xp-wrap{{margin-top:8px;max-width:340px}}
  .xp-lbl{{display:flex;justify-content:space-between;font-size:11px;color:#9ca3af;margin-bottom:4px}}
  .xp-bar{{height:6px;border-radius:999px;background:rgba(255,255,255,0.09);overflow:hidden}}
  .xp-fill{{height:100%;background:{accent};width:{st['xpPct']}%}}
  .sec-t{{font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:0.06em;color:#9ca3af;margin-bottom:8px}}
  .stats{{display:grid;grid-template-columns:repeat(auto-fit,minmax(135px,1fr));gap:10px}}
  .stat{{padding:11px 13px;border-radius:8px;background:rgba(255,255,255,0.035);border:1px solid rgba(255,255,255,0.08)}}
  .sl{{font-size:11px;color:#9ca3af}}.sv{{font-size:18px;font-weight:700;color:#fff;margin-top:2px}}
  .games{{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:10px}}
  .g-item{{display:flex;gap:10px;align-items:center;padding:8px 10px;border-radius:8px;background:rgba(255,255,255,0.035);border:1px solid rgba(255,255,255,0.08)}}
  .gc{{width:42px;height:56px;border-radius:5px;object-fit:cover;flex-shrink:0;background:rgba(255,255,255,0.07);display:grid;place-items:center;font-weight:700}}
  .gt{{font-size:13px;font-weight:600;color:#fff;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}.gs{{font-size:11px;color:#9ca3af;margin-top:2px}}.gm{{min-width:0;flex:1}}
  .ach-grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:8px}}
  .ach-pill{{display:flex;gap:9px;align-items:center;padding:8px 10px;border-radius:8px;background:rgba(255,255,255,0.035);border:1px solid rgba(255,255,255,0.08)}}
  .ach-ic{{color:{accent};font-size:15px}}.at{{font-size:12.5px;font-weight:600;color:#fff}}.ag{{font-size:11px;color:#9ca3af}}
</style></head><body>
<div class="card">
  <div class="head">
    {f'<img class="av" src="{av_uri}" />' if av_uri else f'<div class="av">{e(pname[:2].upper())}</div>'}
    <div class="id">
      <div class="name-row"><h1>{e(pname)}</h1>{f'<span class="lvl">Level {st["level"]}</span>' if ep.get("showLevel", True) else ''}</div>
      {f'<div class="bio">{e(pbio)}</div>' if pbio else ''}
      {f'<div class="meta">Member since {e(member_since)}</div>' if member_since else ''}
      {f'<div class="xp-wrap"><div class="xp-lbl"><span>{st["totalXp"]:,} XP</span><span>{st["xpInLevel"]}/{st["xpForNext"]} to Lv.{st["level"]+1}</span></div><div class="xp-bar"><div class="xp-fill"></div></div></div>' if ep.get("showXp", True) and st["xpEnabled"] else ''}
    </div>
  </div>
  {f'<div><div class="sec-t">Player Statistics</div><div class="stats">{stats_html}</div></div>' if stat_cards else ''}
  {f'<div><div class="sec-t">Featured Games</div><div class="games">{games_html}</div></div>' if games_html else ''}
  {f'<div><div class="sec-t">Showcased Achievements</div><div class="ach-grid">{ach_html}</div></div>' if ach_html else ''}
</div></body></html>"""


class RequestHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def _send_json(self, obj, code=200):
        payload = json.dumps(obj).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self):
        req_path = self.path.split("?", 1)[0]
        if req_path == "/":
            uri = _get_app_icon_data_uri()
            html_out = HTML_PAGE.replace('"/app-icon.png"', f'"{uri}"').encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(html_out)))
            self.end_headers()
            self.wfile.write(html_out)
        elif req_path == "/api/state":
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            req_rev = qs.get("rev", [""])[0]
            with state_lock:
                if req_rev and req_rev == str(_state_rev):
                    settings = (load_data().get("settings") or {})
                    need_perf = bool(settings.get("showPerfMonitor") or settings.get("enablePerfIntegration"))
                    perf = get_system_perf() if need_perf else None
                    if perf is not None and settings.get("enablePerfIntegration") and settings.get("perfIncludeRtss", True):
                        rtss = get_rtss_fps()
                        perf["rtssRunning"] = rtss["rtssRunning"]
                        perf["fps"] = rtss["fps"]
                    elif perf is not None:
                        perf["rtssRunning"] = False
                        perf["fps"] = None
                    self._send_json({"unchanged": True, "rev": _state_rev, "live": live_status, "perf": perf})
                else:
                    self._send_json(build_state_payload(load_data()))
        elif req_path.startswith("/assets/"):
            fname = os.path.basename(urllib.parse.unquote(req_path[len("/assets/"):]))
            fpath = os.path.join(ASSETS_DIR, fname)
            if fname and os.path.isfile(fpath):
                ctype, _ = mimetypes.guess_type(fpath)
                with open(fpath, "rb") as f:
                    raw = f.read()
                self.send_response(200)
                self.send_header("Content-Type", ctype or "application/octet-stream")
                self.send_header("Content-Length", str(len(raw)))
                self.send_header("Cache-Control", "public, max-age=86400")
                self.end_headers()
                self.wfile.write(raw)
            else:
                self.send_response(404)
                self.end_headers()
        elif req_path.startswith("/fonts/"):
            fname = os.path.basename(urllib.parse.unquote(req_path[len("/fonts/"):]))
            fpath = os.path.join(FONTS_DIR, fname)
            if fname and os.path.isfile(fpath):
                ext = os.path.splitext(fname)[1].lower()
                ctype = (
                    "font/woff2" if ext == ".woff2" else
                    "font/woff" if ext == ".woff" else
                    "font/otf" if ext == ".otf" else
                    "font/ttf"
                )
                with open(fpath, "rb") as f:
                    raw = f.read()
                self.send_response(200)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(raw)))
                self.send_header("Cache-Control", "public, max-age=604800")
                self.end_headers()
                self.wfile.write(raw)
            else:
                self.send_response(404)
                self.end_headers()
        elif req_path == "/app-icon.png":
            raw = _get_app_icon_bytes()
            self.send_response(200)
            self.send_header("Content-Type", "image/png")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            self.wfile.write(raw)
        else:
            self.send_response(404)
            self.end_headers()

    def _is_local_origin_ok(self):
        local_hosts = {"127.0.0.1", "localhost", "::1", "[::1]"}
        host = (self.headers.get("Host") or "").strip().lower()
        if host:
            host_only = host.split(":")[0] if not host.startswith("[") else host.split("]")[0] + "]"
            if host_only not in local_hosts:
                return False
        for hdr in ("Origin", "Referer"):
            val = (self.headers.get(hdr) or "").strip()
            if val:
                p = urllib.parse.urlparse(val)
                if p.scheme not in ("http", "https") or (p.hostname or "").lower() not in {"127.0.0.1", "localhost", "::1"}:
                    return False
        return True

    def do_POST(self):
        if not self._is_local_origin_ok():
            self._send_json({"ok": False, "error": "Forbidden origin"}, 403)
            return
        try:
            length = int(self.headers.get("Content-Length", 0))
        except (TypeError, ValueError):
            self._send_json({"ok": False, "error": "Invalid Content-Length"}, 400)
            return
        if length < 0 or length > 10 * 1024 * 1024:
            self._send_json({"ok": False, "error": "Payload too large"}, 413)
            return
        try:
            body = json.loads(self.rfile.read(length).decode("utf-8")) if length > 0 else {}
            if not isinstance(body, dict):
                self._send_json({"ok": False, "error": "JSON object expected"}, 400)
                return
        except Exception:
            self._send_json({"ok": False, "error": "Malformed JSON payload"}, 400)
            return

        if self.path == "/api/toggle-blur":
            with state_lock:
                live_status["pauseOnBlur"] = not live_status["pauseOnBlur"]
            self._send_json({"ok": True})

        elif self.path == "/api/set-theme":
            theme = body.get("theme", "indigo")
            with state_lock:
                data = load_data()
                prev_theme = data.get("theme", "indigo")
                data["theme"] = theme
                save_data(data)
            apply_window_transparency(main_window, theme)
            needs_relaunch = (prev_theme == "transparent" or theme == "transparent") and (prev_theme != theme)
            self._send_json({"ok": True, "needsRelaunch": needs_relaunch})

        elif self.path == "/api/relaunch":
            self._send_json({"ok": True})
            def _do_relaunch():
                time.sleep(0.18)
                try:
                    remove_tray_icon()
                    if _http_server:
                        _http_server.shutdown()
                        _http_server.server_close()
                except Exception:
                    pass
                try:
                    if getattr(sys, "frozen", False):
                        subprocess.Popen([sys.executable], cwd=APP_DIR, close_fds=True)
                    else:
                        subprocess.Popen([sys.executable, os.path.abspath(__file__)], cwd=APP_DIR, close_fds=True)
                except Exception:
                    pass
                os._exit(0)
            threading.Thread(target=_do_relaunch, daemon=True).start()

        elif self.path == "/api/save-settings":
            patch = body.get("settings", {})
            startup_err = ""
            trigger_update_check = False
            with state_lock:
                data = load_data()
                was_auto_upd = bool(data["settings"].get("autoCheckUpdates"))
                if isinstance(patch, dict):
                    for k, v in patch.items():
                        if k == "masteryThresholds":
                            data["settings"][k] = _normalize_mastery_thresholds(v)
                        elif k == "homePrefs":
                            data["settings"][k] = _normalize_home_prefs(v)
                        elif k == "notifCategories" and isinstance(v, dict):
                            cur_nc = data["settings"].setdefault("notifCategories", {})
                            for ck, cv in v.items():
                                cur_nc[str(ck)] = bool(cv)
                        elif k == "gamepadMappings" and isinstance(v, dict):
                            cur_gm = data["settings"].setdefault("gamepadMappings", {})
                            for mk, mv in v.items():
                                if isinstance(mv, int) and 0 <= mv <= 24:
                                    cur_gm[str(mk)] = mv
                        elif k == "xpPerMinute":
                            try:
                                data["settings"][k] = max(0.1, min(100.0, float(v)))
                            except (TypeError, ValueError):
                                pass
                        elif k == "levelBaseXp":
                            try:
                                data["settings"][k] = max(10, min(10000, int(v)))
                            except (TypeError, ValueError):
                                pass
                        elif k == "streakMinMinutes":
                            try:
                                data["settings"][k] = max(1, min(120, int(v)))
                            except (TypeError, ValueError):
                                pass
                        elif k == "updateCheckHours":
                            try:
                                data["settings"][k] = max(1, min(168, int(v)))
                            except (TypeError, ValueError):
                                pass
                        elif k == "gamepadDeviceIndex":
                            try:
                                data["settings"][k] = max(-1, min(16, int(v)))
                            except (TypeError, ValueError):
                                pass
                        elif k == "uiDensity":
                            if v in ("compact", "comfortable", "spacious"):
                                data["settings"][k] = v
                        elif k == "borderIntensity":
                            if v in ("subtle", "default", "crisp"):
                                data["settings"][k] = v
                        elif k == "animationLevel":
                            if v in ("full", "reduced", "none"):
                                data["settings"][k] = v
                        elif k == "defaultFilter":
                            if v in ("all", "installed", "favorites", "unplayed", "updates"):
                                data["settings"][k] = v
                        elif k in data["settings"]:
                            data["settings"][k] = v
                    if "runOnStartup" in patch:
                        ok_st, err_st = set_windows_startup(bool(patch["runOnStartup"]))
                        if not ok_st:
                            startup_err = err_st
                    if bool(data["settings"].get("autoCheckUpdates")) and not was_auto_upd:
                        trigger_update_check = True
                    save_data(data)
            if trigger_update_check:
                def _bg_check_upd():
                    try:
                        check_game_updates(force=False)
                    except Exception:
                        pass
                threading.Thread(target=_bg_check_upd, daemon=True).start()
            self._send_json({"ok": True, "settings": data["settings"], "warning": startup_err})

        elif self.path == "/api/reset-settings":
            cat = (body.get("category") or "all").strip().lower()
            with state_lock:
                data = load_data()
                push_undo(f"Reset settings ({cat})", data)
                if cat == "profile":
                    p = data.setdefault("profile", {})
                    p["hiddenStats"] = []
                    p["sectionOrder"] = ["overview", "showcase", "milestones"]
                elif cat in SETTINGS_CATEGORY_KEYS:
                    for sk in SETTINGS_CATEGORY_KEYS[cat]:
                        if sk in DEFAULT_SETTINGS:
                            data["settings"][sk] = copy.deepcopy(DEFAULT_SETTINGS[sk])
                    if cat == "appearance":
                        data["theme"] = "indigo"
                        apply_window_transparency(main_window, "indigo")
                else:
                    # Reset all settings categories safely without wiping games/sessions/vault
                    preserved_fonts = list(data["settings"].get("importedFonts") or [])
                    data["settings"] = copy.deepcopy(DEFAULT_SETTINGS)
                    data["settings"]["importedFonts"] = preserved_fonts
                    data["theme"] = "indigo"
                    set_windows_startup(False)
                    apply_window_transparency(main_window, "indigo")
                save_data(data)
            self._send_json({"ok": True, "settings": data["settings"], "theme": data.get("theme", "indigo"), "profile": data.get("profile", {})})

        elif self.path == "/api/quick-launch-pin":
            game_id = body.get("gameId", "").strip()
            mode = body.get("mode", "toggle")
            with state_lock:
                data = load_data()
                ql = data.setdefault("quickLaunch", [])
                if not any(g["id"] == game_id for g in data["games"]):
                    self._send_json({"ok": False})
                    return
                if mode == "add":
                    if game_id not in ql:
                        ql.append(game_id)
                    pinned = True
                elif mode == "remove":
                    data["quickLaunch"] = [x for x in ql if x != game_id]
                    pinned = False
                else:
                    if game_id in ql:
                        data["quickLaunch"] = [x for x in ql if x != game_id]
                        pinned = False
                    else:
                        ql.append(game_id)
                        pinned = True
                save_data(data)
            self._send_json({"ok": True, "pinned": pinned})

        elif self.path == "/api/quick-launch-reorder":
            with state_lock:
                data = load_data()
                ql = list(data.get("quickLaunch", []))
                if isinstance(body.get("order"), list):
                    valid = {g["id"] for g in data["games"]}
                    ql = [gid for gid in body["order"] if gid in valid]
                else:
                    gid = body.get("gameId", "")
                    try:
                        direction = int(body.get("direction", 0))
                    except (TypeError, ValueError):
                        direction = 0
                    if gid in ql and direction in (-1, 1):
                        idx = ql.index(gid)
                        nxt = idx + direction
                        if 0 <= nxt < len(ql):
                            push_undo("Reorder Quick Launch", data)
                            ql[idx], ql[nxt] = ql[nxt], ql[idx]
                data["quickLaunch"] = ql
                save_data(data)
            self._send_json({"ok": True, "quickLaunch": data["quickLaunch"]})

        elif self.path == "/api/play-next":
            mode = (body.get("mode") or "toggle").strip()
            game_id = (body.get("gameId") or "").strip()
            with state_lock:
                data = load_data()
                valid_ids = {g["id"] for g in data["games"]}
                pn = [gid for gid in (data.get("playNext") or []) if gid in valid_ids]
                queued = game_id in pn
                if mode in ("add", "remove", "toggle"):
                    if game_id not in valid_ids:
                        self._send_json({"ok": False, "error": "Game not found"})
                        return
                    push_undo("Update Play Next queue", data)
                    if mode == "add":
                        if game_id not in pn:
                            pn.append(game_id)
                        queued = True
                    elif mode == "remove":
                        pn = [x for x in pn if x != game_id]
                        queued = False
                    else:
                        if game_id in pn:
                            pn = [x for x in pn if x != game_id]
                            queued = False
                        else:
                            pn.append(game_id)
                            queued = True
                elif mode == "reorder":
                    if isinstance(body.get("order"), list):
                        push_undo("Reorder Play Next queue", data)
                        pn = [gid for gid in body["order"] if gid in valid_ids]
                    else:
                        try:
                            direction = int(body.get("direction", 0))
                        except (TypeError, ValueError):
                            direction = 0
                        if game_id in pn and direction in (-1, 1):
                            idx = pn.index(game_id)
                            nxt = idx + direction
                            if 0 <= nxt < len(pn):
                                push_undo("Reorder Play Next queue", data)
                                pn[idx], pn[nxt] = pn[nxt], pn[idx]
                data["playNext"] = pn
                save_data(data)
            self._send_json({"ok": True, "playNext": data["playNext"], "queued": queued})

        elif self.path == "/api/bulk-action":
            action = body.get("action", "")
            game_ids = set(body.get("gameIds") or [])
            category = (body.get("category") or "").strip()
            bulk_genre = body.get("genre")
            bulk_args = body.get("launchArgs")
            with state_lock:
                data = load_data()
                push_undo(f"Bulk {action}", data)
                ql = data.setdefault("quickLaunch", [])
                if action == "pin":
                    for gid in body.get("gameIds") or []:
                        if any(g["id"] == gid for g in data["games"]) and gid not in ql:
                            ql.append(gid)
                elif action == "unpin":
                    data["quickLaunch"] = [x for x in ql if x not in game_ids]
                elif action == "add-category" and category:
                    if category not in data["collections"]:
                        data["collections"].append(category)
                    for g in data["games"]:
                        if g["id"] in game_ids and category not in g.setdefault("collections", []):
                            g["collections"].append(category)
                elif action == "move-category" and category:
                    if category not in data["collections"]:
                        data["collections"].append(category)
                    for g in data["games"]:
                        if g["id"] in game_ids:
                            had_fav = "Favorites" in (g.get("collections") or []) and category != "Favorites"
                            g["collections"] = (["Favorites"] if had_fav else []) + [category]
                            log_history_event(data, "collection_moved", g["id"], g["title"], f"Moved to {category}")
                elif action == "bulk-edit":
                    for g in data["games"]:
                        if g["id"] in game_ids:
                            if bulk_genre is not None and str(bulk_genre).strip():
                                g["genre"] = str(bulk_genre).strip()
                            if bulk_args is not None:
                                g["launchArgs"] = str(bulk_args).strip()
                elif action == "remove":
                    for gid in list(game_ids):
                        _remove_game_by_id(data, gid)
                save_data(data)
            self._send_json({"ok": True, "count": len(game_ids)})

        elif self.path == "/api/fetch-missing-metadata":
            updated = 0
            needs_match = []
            with state_lock:
                snap = load_data()
                settings = snap.get("settings") or {}
                if settings.get("offlineMode"):
                    self._send_json({"ok": False, "updated": 0, "error": "Offline Mode is enabled."})
                    return
                candidates = copy.deepcopy(snap.get("games", []))

            # Perform all IGDB/SGDB/Steam/PCGW network calls outside state_lock
            updates_by_id = {}
            for g in candidates:
                ca = g.get("customArt") or {}
                cur_logo = g.get("logoUrl") or ""
                needs_meta = not (g.get("metadata") or {}).get("igdbId")
                needs_logo = (not cur_logo) or (not ca.get("logo") and "/header.jpg" in cur_logo)
                needs_banner = not g.get("bannerUrl")
                needs_icon = not g.get("iconUrl")
                needs_genre = not g.get("genre")
                needs_notes = not (g.get("notes") or "").strip()

                if needs_meta or needs_logo or needs_banner or needs_icon:
                    ident = identify_and_fetch_game(
                        raw_title=g.get("title", ""),
                        exe_path=g.get("launchPath", ""),
                        exe_name=g.get("exeName", ""),
                        fetch_art=True,
                    )
                    if ident.get("confident") and ident.get("metadata"):
                        updates_by_id[g["id"]] = ("igdb", ident)
                        continue
                    if ident.get("status") == "needs_selection":
                        updates_by_id[g["id"]] = ("needs_selection", ident)
                        needs_match.append({"gameId": g["id"], "title": g["title"], "candidates": ident.get("candidates", [])[:5]})
                        continue

                if needs_logo or needs_banner or needs_icon or needs_genre or needs_notes:
                    info = fetch_online_game_info(g["title"], include_notes=needs_notes)
                    updates_by_id[g["id"]] = ("legacy", info, needs_banner, needs_icon, needs_genre, needs_notes)

            with state_lock:
                data = load_data()
                for g in data["games"]:
                    upd = updates_by_id.get(g["id"])
                    if not upd:
                        continue
                    if upd[0] == "igdb":
                        _apply_igdb_metadata_to_game(g, upd[1]["metadata"], artwork=upd[1].get("artwork"), force_art=False)
                        g["metadataStatus"] = "matched"
                        updated += 1
                    elif upd[0] == "needs_selection":
                        g["metadataStatus"] = "needs_selection"
                    elif upd[0] == "legacy":
                        _, info, needs_banner, needs_icon, needs_genre, needs_notes = upd
                        ca = g.get("customArt") or {}
                        cur_logo = g.get("logoUrl") or ""
                        changed = False
                        if info["logoUrl"] and not ca.get("logo") and (not cur_logo or ("/header.jpg" in cur_logo and "capsule_616x353" in info["logoUrl"])):
                            g["logoUrl"] = info["logoUrl"]
                            changed = True
                        if info["bannerUrl"] and not ca.get("banner") and needs_banner:
                            g["bannerUrl"] = info["bannerUrl"]
                            changed = True
                        if info["iconUrl"] and not ca.get("icon") and needs_icon:
                            g["iconUrl"] = info["iconUrl"]
                            changed = True
                        if info["genre"] and needs_genre:
                            g["genre"] = info["genre"]
                            changed = True
                        if info["notes"] and needs_notes:
                            g["notes"] = info["notes"]
                            changed = True
                        if changed:
                            updated += 1
                save_data(data)
            self._send_json({"ok": True, "updated": updated, "needsMatch": needs_match})

        elif self.path == "/api/metadata-credentials":
            status = _save_api_credentials(
                igdb_client_id=body.get("igdbClientId"),
                igdb_client_secret=body.get("igdbClientSecret"),
                steamgriddb_api_key=body.get("steamgriddbApiKey"),
                clear_igdb=bool(body.get("clearIgdb")),
                clear_sgdb=bool(body.get("clearSgdb")),
            )
            _state_rev_bump()
            self._send_json({"ok": True, "metadataStatus": status})

        elif self.path == "/api/metadata-test":
            res_igdb = igdb_search_games("Hades", limit=1, force_refresh=True)
            res_sgdb = sgdb_search_games("Hades", force_refresh=True)
            status = _get_metadata_service_status()
            self._send_json({
                "ok": bool(res_igdb.get("ok") or res_sgdb.get("ok")),
                "igdbOk": bool(res_igdb.get("ok")),
                "igdbError": res_igdb.get("error", ""),
                "sgdbOk": bool(res_sgdb.get("ok") and not res_sgdb.get("error")),
                "sgdbError": res_sgdb.get("error", ""),
                "metadataStatus": status,
            })

        elif self.path == "/api/metadata-clear-cache":
            _clear_meta_cache()
            self._send_json({"ok": True, "metadataStatus": _get_metadata_service_status()})

        elif self.path == "/api/metadata-search":
            game_id = (body.get("gameId") or "").strip()
            raw_query = (body.get("query") or "").strip()
            exe_path = (body.get("exePath") or "").strip()
            force_refresh = bool(body.get("forceRefresh"))
            if game_id and (not raw_query or not exe_path):
                data = load_data()
                g = next((x for x in data["games"] if x["id"] == game_id), None)
                if g:
                    raw_query = raw_query or g.get("title", "")
                    exe_path = exe_path or g.get("launchPath", "")
            primary, variants = _normalize_game_query(raw_title=raw_query, exe_path=exe_path)
            search_term = raw_query if body.get("query") else (primary or raw_query)
            res = igdb_search_games(search_term, limit=12, force_refresh=force_refresh)
            results = res.get("results") or []
            _, _, confident, _ = _select_confident_match(variants or [search_term], results)
            self._send_json({
                "ok": bool(res.get("ok")),
                "query": search_term,
                "normalizedQuery": primary,
                "results": results,
                "confident": confident,
                "cached": bool(res.get("cached")),
                "error": res.get("error", ""),
                "metadataStatus": _get_metadata_service_status(),
            })

        elif self.path == "/api/metadata-apply":
            game_id = (body.get("gameId") or "").strip()
            igdb_id = body.get("igdbId")
            passed_meta = body.get("metadata")
            apply_artwork = bool(body.get("applyArtwork", True))
            force_art = bool(body.get("forceArt", False))
            replace_title = bool(body.get("replaceTitle", False))

            meta = passed_meta if isinstance(passed_meta, dict) and passed_meta.get("igdbId") else None
            if not meta and igdb_id:
                meta, err = igdb_get_game(igdb_id, force_refresh=False)
                if not meta:
                    self._send_json({"ok": False, "error": err or "Could not load game metadata from IGDB."})
                    return
            if not meta:
                self._send_json({"ok": False, "error": "Missing metadata payload or IGDB ID."})
                return

            art_bundle = None
            if apply_artwork:
                creds = _load_api_credentials()
                if creds["steamgriddb_api_key"]:
                    s_res = sgdb_search_games(query=meta.get("title", ""), force_refresh=False)
                    if s_res.get("ok") and s_res.get("results"):
                        chosen = s_res["results"][0]
                        a_res = sgdb_get_artwork(chosen["id"], force_refresh=False)
                        if a_res.get("ok"):
                            art_bundle = {"sgdbId": chosen["id"], "artwork": a_res["artwork"]}

            with state_lock:
                data = load_data()
                g = next((x for x in data["games"] if x["id"] == game_id), None)
                if not g:
                    self._send_json({"ok": False, "error": "Game not found."})
                    return
                push_undo(f"Apply metadata: {g['title']}", data)
                if replace_title and meta.get("title"):
                    g["title"] = meta["title"]
                _apply_igdb_metadata_to_game(g, meta, artwork=art_bundle, force_art=force_art)
                g["metadataStatus"] = "matched"
                log_history_event(data, "metadata_updated", g["id"], g["title"], f"Matched IGDB #{meta.get('igdbId')}")
                save_data(data)
            self._send_json({"ok": True, "game": g})

        elif self.path == "/api/metadata-refresh":
            game_id = (body.get("gameId") or "").strip()
            force_art = bool(body.get("forceArt", False))
            with state_lock:
                snap = load_data()
                snap_settings = snap.get("settings") or {}
                if snap_settings.get("offlineMode"):
                    self._send_json({"ok": False, "error": "Offline Mode is enabled in Settings."})
                    return
                g_snap = next((x for x in snap["games"] if x["id"] == game_id), None)
                if not g_snap:
                    self._send_json({"ok": False, "error": "Game not found."})
                    return
                igdb_id = (g_snap.get("metadata") or {}).get("igdbId")
                sgdb_id = (g_snap.get("metadata") or {}).get("sgdbId")
                g_title = g_snap.get("title", "")
                g_lp = g_snap.get("launchPath", "")
                g_exe = g_snap.get("exeName", "")
                g_appid = _extract_steam_appid(g_snap)
                enable_sgdb = bool(snap_settings.get("enableSgdbArt", True))

            meta = None
            err = ""
            art_bundle = None
            ident = None
            if igdb_id:
                meta, err = igdb_get_game(igdb_id, force_refresh=True)
            if meta:
                creds = _load_api_credentials()
                if enable_sgdb and creds["steamgriddb_api_key"]:
                    if sgdb_id:
                        a_res = sgdb_get_artwork(sgdb_id, force_refresh=True)
                        if a_res.get("ok"):
                            art_bundle = {"sgdbId": sgdb_id, "artwork": a_res["artwork"]}
                    else:
                        s_res = sgdb_search_games(query=meta.get("title") or g_title, steam_appid=g_appid, force_refresh=True)
                        if s_res.get("ok") and s_res.get("results"):
                            chosen = s_res["results"][0]
                            a_res = sgdb_get_artwork(chosen["id"], force_refresh=True)
                            if a_res.get("ok"):
                                art_bundle = {"sgdbId": chosen["id"], "artwork": a_res["artwork"]}
                with state_lock:
                    data = load_data()
                    g = next((x for x in data["games"] if x["id"] == game_id), None)
                    if not g:
                        self._send_json({"ok": False, "error": "Game not found."})
                        return
                    push_undo(f"Refresh metadata: {g['title']}", data)
                    _apply_igdb_metadata_to_game(g, meta, artwork=art_bundle, force_art=force_art)
                    g["metadataStatus"] = "matched"
                    log_history_event(data, "metadata_updated", g["id"], g["title"], "Refreshed metadata from IGDB")
                    save_data(data)
                self._send_json({"ok": True, "status": "refreshed", "game": g})
                return

            ident = identify_and_fetch_game(
                raw_title=g_title,
                exe_path=g_lp,
                exe_name=g_exe,
                fetch_art=True,
                force_refresh=True,
            )
            if ident.get("confident") and ident.get("metadata"):
                with state_lock:
                    data = load_data()
                    g = next((x for x in data["games"] if x["id"] == game_id), None)
                    if not g:
                        self._send_json({"ok": False, "error": "Game not found."})
                        return
                    push_undo(f"Refresh metadata: {g['title']}", data)
                    _apply_igdb_metadata_to_game(g, ident["metadata"], artwork=ident.get("artwork"), force_art=force_art)
                    g["metadataStatus"] = "matched"
                    save_data(data)
                self._send_json({"ok": True, "status": "matched", "game": g})
            elif ident.get("status") == "needs_selection":
                self._send_json({
                    "ok": False,
                    "needsSelection": True,
                    "query": ident.get("query", g_title),
                    "candidates": ident.get("candidates", []),
                    "error": "Multiple possible matches found. Please select the exact game.",
                })
            else:
                self._send_json({
                    "ok": False,
                    "status": ident.get("status", "not_found"),
                    "error": err or ident.get("error") or "No matching IGDB metadata found.",
                })

        elif self.path == "/api/artwork-search":
            game_id = (body.get("gameId") or "").strip()
            query = (body.get("query") or "").strip()
            sgdb_id = body.get("sgdbId")
            styles = (body.get("styles") or "").strip() or None
            dimensions = (body.get("dimensions") or "").strip() or None
            force_refresh = bool(body.get("forceRefresh"))
            steam_appid = ""
            if game_id:
                with state_lock:
                    data = load_data()
                    g = next((x for x in data["games"] if x["id"] == game_id), None)
                    if g:
                        query = query or ((g.get("metadata") or {}).get("title") or g.get("title", ""))
                        steam_appid = _extract_steam_appid(g)
                    if not sgdb_id and not body.get("query"):
                        sgdb_id = (g.get("metadata") or {}).get("sgdbId")

            sgdb_games = []
            if query or steam_appid:
                s_res = sgdb_search_games(query=query, steam_appid=steam_appid, force_refresh=force_refresh)
                if not s_res.get("ok") and s_res.get("error"):
                    self._send_json({"ok": False, "sgdbGames": [], "artwork": {}, "error": s_res["error"]})
                    return
                sgdb_games = s_res.get("results") or []
                if not sgdb_id and sgdb_games:
                    sgdb_id = sgdb_games[0]["id"]

            if not sgdb_id:
                self._send_json({"ok": False, "sgdbGames": sgdb_games, "artwork": {}, "error": "No matching SteamGridDB game found."})
                return

            a_res = sgdb_get_artwork(sgdb_id, styles=styles, dimensions=dimensions, force_refresh=force_refresh)
            self._send_json({
                "ok": bool(a_res.get("ok")),
                "selectedSgdbId": sgdb_id,
                "sgdbGames": sgdb_games,
                "artwork": a_res.get("artwork") or {},
                "cached": bool(a_res.get("cached")),
                "error": a_res.get("error", ""),
            })

        elif self.path == "/api/artwork-apply":
            game_id = (body.get("gameId") or "").strip()
            slot = (body.get("slot") or "").strip()
            url = (body.get("url") or "").strip()
            sgdb_id = body.get("sgdbId")
            if slot not in ("logoUrl", "bannerUrl", "iconUrl", "artLogoUrl"):
                self._send_json({"ok": False, "error": "Invalid artwork slot."})
                return
            if not url:
                self._send_json({"ok": False, "error": "Artwork URL is required."})
                return
            prefix_map = {"logoUrl": "grid", "bannerUrl": "hero", "iconUrl": "icon", "artLogoUrl": "artlogo"}
            local_url = _download_cached_asset(url, prefix=prefix_map[slot])
            with state_lock:
                data = load_data()
                g = next((x for x in data["games"] if x["id"] == game_id), None)
                if not g:
                    self._send_json({"ok": False, "error": "Game not found."})
                    return
                push_undo(f"Update artwork: {g['title']}", data)
                ca = g.setdefault("customArt", {"logo": False, "banner": False, "icon": False})
                if slot == "artLogoUrl":
                    g.setdefault("metadata", {})["artLogoUrl"] = local_url
                else:
                    g[slot] = local_url
                    ca_key = "logo" if slot == "logoUrl" else ("banner" if slot == "bannerUrl" else "icon")
                    ca[ca_key] = True
                if sgdb_id:
                    g.setdefault("metadata", {})["sgdbId"] = sgdb_id
                save_data(data)
            self._send_json({"ok": True, "url": local_url, "game": g})

        elif self.path == "/api/scan-game-online":
            game_id = body.get("gameId", "").strip()
            update_art = bool(body.get("updateArt", True))
            update_notes = bool(body.get("updateNotes", True))
            with state_lock:
                snap = load_data()
                if (snap.get("settings") or {}).get("offlineMode"):
                    self._send_json({"ok": False, "offline": True, "error": "Offline Mode is enabled in Settings."})
                    return
                g_snap = next((x for x in snap["games"] if x["id"] == game_id), None)
                if not g_snap:
                    self._send_json({"ok": False, "error": "Game not found"})
                    return
                g_title = g_snap["title"]

            info = fetch_online_game_info(g_title, include_notes=update_notes)
            with state_lock:
                data = load_data()
                g = next((x for x in data["games"] if x["id"] == game_id), None)
                if not g:
                    self._send_json({"ok": False, "error": "Game not found"})
                    return
                changed = False
                if update_art:
                    if info["logoUrl"]:
                        g["logoUrl"] = info["logoUrl"]
                        changed = True
                    if info["bannerUrl"]:
                        g["bannerUrl"] = info["bannerUrl"]
                        changed = True
                    if info["iconUrl"]:
                        g["iconUrl"] = info["iconUrl"]
                        changed = True
                    if info["genre"] and not g.get("genre"):
                        g["genre"] = info["genre"]
                        changed = True
                if update_notes and info["notes"]:
                    g["notes"] = info["notes"]
                    g.setdefault("noteTabs", {})["general"] = info["notes"]
                    changed = True
                if changed:
                    save_data(data)
            self._send_json({"ok": changed, "notes": g.get("notes", ""), "bannerUrl": g.get("bannerUrl", ""), "logoUrl": g.get("logoUrl", ""), "iconUrl": g.get("iconUrl", "")})

        elif self.path == "/api/clear-sessions":
            with state_lock:
                data = load_data()
                push_undo("Clear session history", data)
                data["sessions"] = []
                data["activeSession"] = None
                for g in data["games"]:
                    g["totalSeconds"] = 0
                    g["lastPlayed"] = ""
                save_data(data)
            self._send_json({"ok": True})

        elif self.path == "/api/reset-data":
            with state_lock:
                data = load_data()
                push_undo("Reset library", data)
                data["games"] = []
                data["sessions"] = []
                data["quickLaunch"] = []
                data["playNext"] = []
                if isinstance(data.get("settings", {}).get("homePrefs"), dict):
                    data["settings"]["homePrefs"]["featuredGameId"] = ""
                data["settings"]["customBg"] = ""
                save_data(data)
                for exe_k in list(GAME_EXECUTABLES.keys()):
                    if exe_k not in DEFAULT_EXECUTABLES:
                        GAME_EXECUTABLES.pop(exe_k, None)
                save_executables(GAME_EXECUTABLES)
                live_status["activeGame"] = None
                live_status["activeExe"] = None
                live_status["isPaused"] = False
                live_status["currentSessionSeconds"] = 0
            self._send_json({"ok": True})

        elif self.path == "/api/save-game-extras":
            game_id = body.get("gameId", "").strip()
            with state_lock:
                data = load_data()
                g = next((x for x in data["games"] if x["id"] == game_id), None)
                if not g:
                    self._send_json({"ok": False, "error": "Game not found"})
                    return
                push_undo(f"Update {g.get('title', 'game')}", data)
                if "notes" in body:
                    g["notes"] = str(body.get("notes") or "")
                    g.setdefault("noteTabs", {})["general"] = g["notes"]
                if "noteTabs" in body and isinstance(body.get("noteTabs"), dict):
                    nt = g.setdefault("noteTabs", {})
                    for k in ("general", "builds", "tips", "story"):
                        if k in body["noteTabs"]:
                            nt[k] = str(body["noteTabs"][k] or "")
                    if "general" in body["noteTabs"]:
                        g["notes"] = nt["general"]
                if "achievements" in body and isinstance(body.get("achievements"), list):
                    old_unlocked = {a.get("title") for a in (g.get("achievements") or []) if a.get("unlocked")}
                    g["achievements"] = body["achievements"]
                    for a in g["achievements"]:
                        if a.get("unlocked") and a.get("title") and a["title"] not in old_unlocked:
                            log_history_event(data, "achievement_unlocked", g["id"], g["title"], a["title"])
                            push_notification(
                                data,
                                "achievements",
                                f"Achievement Unlocked: {g['title']}",
                                a["title"],
                                game_id=g["id"],
                                dedup_key=f"ach_{g['id']}_{a['title']}",
                            )
                if "status" in body:
                    new_st = str(body.get("status") or "").strip()
                    if g.get("status") != new_st:
                        g["status"] = new_st
                        ev_type = "completed" if new_st == "Completed" else "status_changed"
                        log_history_event(data, ev_type, g["id"], g["title"], f"Status -> {new_st or 'None'}")
                if "tags" in body and isinstance(body.get("tags"), list):
                    g["tags"] = [str(t).strip() for t in body["tags"] if str(t).strip()]
                if "launchArgs" in body:
                    g["launchArgs"] = str(body.get("launchArgs") or "").strip()
                save_data(data)
            self._send_json({"ok": True})

        elif self.path == "/api/open-folder":
            target_p = (body.get("path") or "").strip()
            if target_p and "://" not in target_p:
                folder = target_p if os.path.isdir(target_p) else os.path.dirname(target_p)
                if folder and os.path.isdir(folder):
                    try:
                        os.startfile(folder)
                        self._send_json({"ok": True})
                        return
                    except Exception as e:
                        self._send_json({"ok": False, "error": str(e)})
                        return
            self._send_json({"ok": False, "error": "Folder not found on disk"})

        elif self.path == "/api/import-library":
            mode = body.get("mode", "merge")
            picked = ""
            if main_window:
                res = main_window.create_file_dialog(
                    webview.OPEN_DIALOG,
                    allow_multiple=False,
                    file_types=("JSON Backup (*.json)", "All Files (*.*)"),
                )
                if res and len(res) > 0:
                    picked = res[0]
            if not picked or not os.path.isfile(picked):
                self._send_json({"ok": False, "error": "No file selected"})
                return
            try:
                with open(picked, "r", encoding="utf-8") as f:
                    imp = json.load(f)
                if not isinstance(imp, dict) or not isinstance(imp.get("games"), list):
                    self._send_json({"ok": False, "error": "Invalid ChronoPlay backup JSON"})
                    return
                with state_lock:
                    data = load_data()
                    if mode == "replace":
                        data["games"] = []
                        data["sessions"] = []
                    existing_ids = {g["id"] for g in data["games"]}
                    existing_sess_ids = {s["id"] for s in data["sessions"]}
                    added_games = 0
                    for g in imp.get("games", []):
                        if not isinstance(g, dict) or not g.get("title"):
                            continue
                        g.setdefault("id", f"game_{uuid.uuid4().hex[:8]}")
                        g.setdefault("collections", [])
                        g.setdefault("configPaths", [])
                        g.setdefault("lastBackup", "")
                        g.setdefault("launchArgs", "")
                        g.setdefault("genre", "")
                        g.setdefault("iconUrl", "")
                        g.setdefault("logoUrl", "")
                        g.setdefault("bannerUrl", "")
                        g.setdefault("lastPlayed", "")
                        g.setdefault("notes", "")
                        g.setdefault("achievements", [])
                        g.setdefault("addedAt", "")
                        g.setdefault("totalSeconds", 0)
                        if g["id"] not in existing_ids:
                            data["games"].append(g)
                            existing_ids.add(g["id"])
                            added_games += 1
                        exe_n = (g.get("exeName") or "").strip().lower()
                        if exe_n:
                            GAME_EXECUTABLES[exe_n] = {"title": g["title"], "launchPath": g.get("launchPath", "")}
                    for s in imp.get("sessions", []):
                        if isinstance(s, dict) and s.get("id") and s["id"] not in existing_sess_ids:
                            data["sessions"].append(s)
                            existing_sess_ids.add(s["id"])
                    for c in imp.get("collections", []):
                        if isinstance(c, str) and c and c not in data["collections"]:
                            data["collections"].append(c)
                    save_executables(GAME_EXECUTABLES)
                    save_data(data)
                self._send_json({"ok": True, "addedGames": added_games, "totalGames": len(data["games"])})
            except Exception as e:
                self._send_json({"ok": False, "error": str(e)})

        elif self.path == "/api/open-url":
            url = (body.get("url") or "").strip()
            parsed = urllib.parse.urlparse(url)
            host_only = (parsed.hostname or "").lower()
            if parsed.scheme in ("http", "https") and parsed.netloc and host_only not in {"127.0.0.1", "localhost", "::1"}:
                ok = webbrowser.open(url)
                self._send_json({"ok": bool(ok)})
            else:
                self._send_json({"ok": False, "error": "Invalid URL"})

        elif self.path == "/api/toggle-favorite":
            game_id = body.get("gameId", "").strip()
            with state_lock:
                data = load_data()
                g = next((x for x in data["games"] if x["id"] == game_id), None)
                if not g:
                    self._send_json({"ok": False})
                    return
                cols = g.setdefault("collections", [])
                if "Favorites" in cols:
                    g["collections"] = [c for c in cols if c != "Favorites"]
                    fav = False
                    log_history_event(data, "favorite_toggled", g["id"], g["title"], "Removed from Favorites")
                else:
                    cols.append("Favorites")
                    if "Favorites" not in data["collections"]:
                        data["collections"].insert(0, "Favorites")
                    fav = True
                    log_history_event(data, "favorite_toggled", g["id"], g["title"], "Marked as Favorite")
                save_data(data)
            self._send_json({"ok": True, "favorite": fav})

        elif self.path == "/api/add-collection":
            name = body.get("name", "").strip()
            if name:
                with state_lock:
                    data = load_data()
                    if name not in data["collections"]:
                        data["collections"].append(name)
                        save_data(data)
            self._send_json({"ok": True, "name": name})

        elif self.path == "/api/delete-collection":
            name = body.get("name", "").strip()
            if name:
                with state_lock:
                    data = load_data()
                    data["collections"] = [c for c in data.get("collections", []) if c != name]
                    for g in data["games"]:
                        if name in (g.get("collections") or []):
                            g["collections"] = [c for c in g["collections"] if c != name]
                    save_data(data)
            self._send_json({"ok": True})

        elif self.path == "/api/add-scan-folder":
            picked = ""
            if main_window:
                res = main_window.create_file_dialog(webview.FOLDER_DIALOG, allow_multiple=False)
                if res and len(res) > 0:
                    picked = res[0]
            if picked:
                with state_lock:
                    data = load_data()
                    folders = data.setdefault("scanFolders", [])
                    if picked not in folders:
                        folders.append(picked)
                        save_data(data)
                self._send_json({"ok": True, "folder": picked})
            else:
                self._send_json({"ok": False})

        elif self.path == "/api/remove-scan-folder":
            folder = body.get("folder", "")
            with state_lock:
                data = load_data()
                data["scanFolders"] = [f for f in data.get("scanFolders", []) if f != folder]
                save_data(data)
            self._send_json({"ok": True})

        elif self.path == "/api/auto-scan":
            result = scan_pc_for_games()
            self._send_json(result)

        elif self.path == "/api/browse-exe":
            selected = ""
            if main_window:
                result = main_window.create_file_dialog(
                    webview.OPEN_DIALOG,
                    allow_multiple=False,
                    file_types=("Executable Files (*.exe)", "All Files (*.*)"),
                )
                if result and len(result) > 0:
                    selected = result[0]
            if selected:
                exe_name = os.path.basename(selected).lower()
                clean_title, _ = _normalize_game_query(exe_path=selected, exe_name=exe_name)
                if not clean_title:
                    raw_stem = os.path.splitext(os.path.basename(selected))[0]
                    clean_title = raw_stem.replace("_", " ").replace("-", " ").title()
                self._send_json({"path": selected, "exe": exe_name, "suggestedTitle": clean_title})
            else:
                self._send_json({"path": ""})

        elif self.path == "/api/browse-image":
            kind = body.get("kind", "cover")
            selected = ""
            if main_window:
                result = main_window.create_file_dialog(
                    webview.OPEN_DIALOG,
                    allow_multiple=False,
                    file_types=("Image Files (*.png;*.jpg;*.jpeg;*.webp;*.ico;*.bmp;*.gif)", "All Files (*.*)"),
                )
                if result and len(result) > 0:
                    selected = result[0]
            if selected and os.path.isfile(selected):
                ext = os.path.splitext(selected)[1].lower() or ".png"
                safe_kind = kind if kind in ("icon", "cover", "bg", "banner", "avatar", "collection", "cardbg") else "cover"
                fname = f"{safe_kind}_{uuid.uuid4().hex[:10]}{ext}"
                shutil.copy2(selected, os.path.join(ASSETS_DIR, fname))
                self._send_json({"ok": True, "url": f"/assets/{fname}"})
            else:
                self._send_json({"ok": False})

        elif self.path == "/api/fetch-cover":
            title = body.get("title", "").strip()
            if not title:
                self._send_json({"ok": False})
                return
            info = fetch_online_game_info(title, include_notes=True)
            ok = bool(info["logoUrl"] or info["bannerUrl"] or info["iconUrl"] or info["genre"] or info["notes"])
            self._send_json({
                "ok": ok,
                "logoUrl": info["logoUrl"],
                "bannerUrl": info["bannerUrl"],
                "iconUrl": info["iconUrl"],
                "genre": info["genre"],
                "notes": info["notes"],
            })

        elif self.path == "/api/locate-game":
            game_id = body.get("gameId", "").strip()
            selected = ""
            if main_window:
                result = main_window.create_file_dialog(
                    webview.OPEN_DIALOG,
                    allow_multiple=False,
                    file_types=("Executable Files (*.exe)", "All Files (*.*)"),
                )
                if result and len(result) > 0:
                    selected = result[0]
            if selected:
                exe_name = os.path.basename(selected).lower()
                with state_lock:
                    data = load_data()
                    g = next((x for x in data["games"] if x["id"] == game_id), None)
                    if not g:
                        self._send_json({"ok": False, "error": "Game not found"})
                        return
                    old_exe = (g.get("exeName") or "").strip().lower()
                    g["launchPath"] = selected
                    g["exeName"] = exe_name
                    save_data(data)
                    if old_exe and old_exe != exe_name and not any((x.get("exeName") or "").strip().lower() == old_exe for x in data["games"]):
                        GAME_EXECUTABLES.pop(old_exe, None)
                    GAME_EXECUTABLES[exe_name] = {"title": g["title"], "launchPath": selected}
                    save_executables(GAME_EXECUTABLES)
                self._send_json({"ok": True, "path": selected, "exe": exe_name, "title": g["title"]})
            else:
                self._send_json({"ok": False})

        elif self.path == "/api/add-game":
            game_id = body.get("gameId") or None
            title = body.get("title", "").strip()
            exe = body.get("exe", "").strip().lower()
            launch_path = body.get("launchPath", "").strip()
            launch_args = body.get("launchArgs", "").strip()
            genre = body.get("genre", "").strip()
            logo_url = body.get("logoUrl", None)
            icon_url = body.get("iconUrl", None)
            banner_url = body.get("bannerUrl", None)
            collections = body.get("collections", [])
            custom_art = body.get("customArt") if isinstance(body.get("customArt"), dict) else None
            saved_game = None
            if title and exe:
                if not exe.endswith(".exe"):
                    exe += ".exe"
                pref = None
                if not game_id:
                    with state_lock:
                        snap = load_data()
                        snap_settings = dict(snap.get("settings") or {})
                    pref = _prefetch_online_metadata(
                        snap_settings,
                        title,
                        exe_path=launch_path,
                        exe_name=exe,
                        has_logo=bool(isinstance(logo_url, str) and logo_url.strip()),
                        has_banner=bool(isinstance(banner_url, str) and banner_url.strip()),
                        has_icon=bool(isinstance(icon_url, str) and icon_url.strip()),
                        has_genre=bool(genre),
                        has_notes=False,
                    )
                with state_lock:
                    data = load_data()
                    push_undo(f"Edit {title}" if game_id else f"Add {title}", data)
                    old_exe = ""
                    if game_id:
                        existing = next((x for x in data["games"] if x["id"] == game_id), None)
                        if existing:
                            old_exe = (existing.get("exeName") or "").strip().lower()
                    saved_game = get_or_create_game(
                        data,
                        title,
                        exe,
                        launch_path,
                        collections=collections,
                        launch_args=launch_args,
                        genre=genre,
                        logo_url=logo_url.strip() if isinstance(logo_url, str) else None,
                        icon_url=icon_url.strip() if isinstance(icon_url, str) else None,
                        banner_url=banner_url.strip() if isinstance(banner_url, str) else None,
                        game_id=game_id,
                        custom_art=custom_art,
                        prefetched=pref,
                    )
                    if old_exe and old_exe != exe and not any((x.get("exeName") or "").strip().lower() == old_exe for x in data["games"]):
                        GAME_EXECUTABLES.pop(old_exe, None)
                    GAME_EXECUTABLES[exe] = {"title": saved_game["title"], "launchPath": saved_game.get("launchPath", "")}
                    save_executables(GAME_EXECUTABLES)
                    if live_status.get("activeGame") and live_status["activeGame"].get("id") == saved_game["id"]:
                        live_status["activeGame"] = saved_game
                    if isinstance(body.get("tags"), list):
                        saved_game["tags"] = [str(t).strip() for t in body["tags"] if str(t).strip()]
                    if isinstance(body.get("installDir"), str) and body.get("installDir").strip():
                        saved_game["installDir"] = body.get("installDir").strip()
                    if "status" in body:
                        new_st = str(body.get("status") or "").strip()
                        if saved_game.get("status") != new_st:
                            saved_game["status"] = new_st
                            log_history_event(data, "completed" if new_st == "Completed" else "status_changed", saved_game["id"], saved_game["title"], f"Status -> {new_st or 'None'}")
                    save_data(data)
            self._send_json({
                "ok": True,
                "gameId": saved_game["id"] if saved_game else "",
                "metadataStatus": saved_game.get("metadataStatus", "") if saved_game else "",
                "metadataApplied": bool((saved_game.get("metadata") or {}).get("igdbId")) if saved_game else False,
            })

        elif self.path == "/api/delete-game":
            game_id = body.get("gameId", "").strip()
            with state_lock:
                data = load_data()
                push_undo("Remove game", data)
                target = _remove_game_by_id(data, game_id)
                if not target:
                    _undo_stack.pop()
                    self._send_json({"ok": False, "error": "Game not found"})
                    return
                save_data(data)
            self._send_json({"ok": True, "title": target.get("title", "Game")})

        elif self.path == "/api/launch":
            game_id = body.get("gameId", "")
            with state_lock:
                data = load_data()
                target_game = next((g for g in data["games"] if g["id"] == game_id), None)
                global_args = (data.get("settings") or {}).get("defaultLaunchArgs", "").strip()
            if not target_game:
                self._send_json({"ok": False, "error": "Game not found"})
                return
            combined_args = " ".join(x for x in [global_args, target_game.get("launchArgs", "").strip()] if x)
            ok, msg = launch_game_target(target_game.get("launchPath", ""), combined_args)
            if ok:
                with state_lock:
                    d2 = load_data()
                    log_history_event(d2, "launched", target_game["id"], target_game["title"], f"Launched via {target_game.get('exeName') or 'URI'}")
                    save_data(d2)
            self._send_json({"ok": ok, "title": target_game["title"], "error": msg})

        elif self.path == "/api/vault-pick":
            game_id = body.get("gameId", "")
            kind = body.get("kind", "file")
            picked = ""
            if main_window:
                mode = webview.FOLDER_DIALOG if kind == "folder" else webview.OPEN_DIALOG
                res = main_window.create_file_dialog(mode, allow_multiple=False)
                if res and len(res) > 0:
                    picked = res[0]
            if picked:
                with state_lock:
                    data = load_data()
                    g = next((x for x in data["games"] if x["id"] == game_id), None)
                    if g and picked not in g["configPaths"]:
                        g["configPaths"].append(picked)
                        save_data(data)
                self._send_json({"ok": True})
            else:
                self._send_json({"ok": False})

        elif self.path == "/api/vault-remove":
            game_id = body.get("gameId", "")
            try:
                idx = int(body.get("index", -1))
            except (TypeError, ValueError):
                idx = -1
            with state_lock:
                data = load_data()
                g = next((x for x in data["games"] if x["id"] == game_id), None)
                if g and 0 <= idx < len(g["configPaths"]):
                    g["configPaths"].pop(idx)
                    save_data(data)
            self._send_json({"ok": True})

        elif self.path == "/api/vault-sync":
            game_id = body.get("gameId", "")
            action = body.get("action", "backup")
            backup_id = body.get("backupId", "")
            label = body.get("label", "")
            with state_lock:
                data = load_data()
                g = next((x for x in data["games"] if x["id"] == game_id), None)
                if not g:
                    self._send_json({"ok": False, "message": "Game not found"})
                    return
                if action == "backup":
                    ok, msg = backup_game_configs(g, label=label)
                    push_notification(
                        data,
                        "backups",
                        f"Backup {'Completed' if ok else 'Failed'}: {g['title']}",
                        msg,
                        game_id=g["id"],
                    )
                elif action == "delete-backup":
                    ok, msg = delete_game_backup(g, backup_id)
                else:
                    ok, msg = restore_game_configs(g, backup_id=backup_id)
                save_data(data)
            self._send_json({"ok": ok, "message": msg})

        elif self.path == "/api/undo":
            with state_lock:
                if not _undo_stack:
                    self._send_json({"ok": False, "error": "Nothing to undo"})
                    return
                snap = _undo_stack.pop()
                save_data(snap["data"])
                GAME_EXECUTABLES.clear()
                GAME_EXECUTABLES.update(snap["exes"])
                save_executables(GAME_EXECUTABLES)
            self._send_json({"ok": True, "label": snap["label"]})

        elif self.path == "/api/find-duplicates":
            with state_lock:
                data = load_data()
                games = data.get("games") or []
                buckets = {}
                for g in games:
                    key = _norm_title(g.get("title", "")) or _norm_path(g.get("launchPath", "")) or (g.get("exeName") or "").lower()
                    if not key:
                        continue
                    buckets.setdefault(key, []).append({
                        "id": g["id"],
                        "title": g.get("title", ""),
                        "exeName": g.get("exeName", ""),
                        "launchPath": g.get("launchPath", ""),
                        "totalSeconds": g.get("totalSeconds", 0),
                    })
                groups = [v for v in buckets.values() if len(v) > 1]
            self._send_json({"ok": True, "groups": groups})

        elif self.path == "/api/merge-duplicates":
            keep_id = (body.get("keepId") or "").strip()
            merge_ids = [x for x in (body.get("mergeIds") or []) if x and x != keep_id]
            with state_lock:
                data = load_data()
                keep = next((g for g in data["games"] if g["id"] == keep_id), None)
                if not keep or not merge_ids:
                    self._send_json({"ok": False, "error": "Invalid merge selection"})
                    return
                push_undo(f"Merge duplicates into {keep.get('title')}", data)
                for mid in merge_ids:
                    dup = next((g for g in data["games"] if g["id"] == mid), None)
                    if not dup:
                        continue
                    keep["totalSeconds"] = int(keep.get("totalSeconds") or 0) + int(dup.get("totalSeconds") or 0)
                    for c in dup.get("collections") or []:
                        if c not in keep.setdefault("collections", []):
                            keep["collections"].append(c)
                    for p_cfg in dup.get("configPaths") or []:
                        if p_cfg not in keep.setdefault("configPaths", []):
                            keep["configPaths"].append(p_cfg)
                    for mod in dup.get("modLinks") or []:
                        if mod not in keep.setdefault("modLinks", []):
                            keep["modLinks"].append(mod)
                    if not keep.get("notes") and dup.get("notes"):
                        keep["notes"] = dup["notes"]
                    for s in data.get("sessions") or []:
                        if s.get("gameId") == mid:
                            s["gameId"] = keep_id
                    _remove_game_by_id(data, mid)
                save_data(data)
            self._send_json({"ok": True})

        elif self.path == "/api/mod-pick":
            kind = body.get("kind", "exe")
            picked = ""
            if main_window:
                mode = webview.FOLDER_DIALOG if kind == "folder" else webview.OPEN_DIALOG
                ft = None if kind == "folder" else ("Executables & Batch (*.exe;*.bat;*.cmd)", "All Files (*.*)")
                kwargs = {"allow_multiple": False}
                if ft:
                    kwargs["file_types"] = ft
                res = main_window.create_file_dialog(mode, **kwargs)
                if res and len(res) > 0:
                    picked = res[0]
            if picked:
                name = os.path.splitext(os.path.basename(picked.rstrip("\\/")))[0] or "Mods"
                self._send_json({"ok": True, "path": picked, "suggestedName": name})
            else:
                self._send_json({"ok": False})

        elif self.path == "/api/mod-save":
            game_id = (body.get("gameId") or "").strip()
            action = body.get("action", "add")
            with state_lock:
                data = load_data()
                g = next((x for x in data["games"] if x["id"] == game_id), None)
                if not g:
                    self._send_json({"ok": False, "error": "Game not found"})
                    return
                mods = g.setdefault("modLinks", [])
                push_undo(f"Edit mod links ({g.get('title')})", data)
                if action == "add":
                    mods.append({
                        "id": f"mod_{uuid.uuid4().hex[:8]}",
                        "name": (body.get("name") or "Mod Shortcut").strip(),
                        "path": (body.get("path") or "").strip(),
                        "args": (body.get("args") or "").strip(),
                        "kind": (body.get("kind") or "exe").strip(),
                    })
                elif action == "delete":
                    mid = (body.get("modId") or "").strip()
                    g["modLinks"] = [m for m in mods if m.get("id") != mid]
                save_data(data)
            self._send_json({"ok": True})

        elif self.path == "/api/mod-launch":
            game_id = (body.get("gameId") or "").strip()
            mod_id = (body.get("modId") or "").strip()
            with state_lock:
                data = load_data()
                g = next((x for x in data["games"] if x["id"] == game_id), None)
                mod = next((m for m in (g.get("modLinks") or []) if m.get("id") == mod_id), None) if g else None
            if not mod:
                self._send_json({"ok": False, "error": "Mod shortcut not found"})
                return
            target = (mod.get("path") or "").strip()
            kind = mod.get("kind", "exe")
            try:
                if kind == "url" or target.startswith(("http://", "https://", "nxm://")):
                    webbrowser.open(target)
                    self._send_json({"ok": True})
                elif kind == "folder" or os.path.isdir(target):
                    os.startfile(target)
                    self._send_json({"ok": True})
                else:
                    ok, msg = launch_game_target(target, mod.get("args", ""))
                    self._send_json({"ok": ok, "error": msg})
            except Exception as e:
                self._send_json({"ok": False, "error": str(e)})

        elif self.path == "/api/export":
            fmt = (body.get("format") or "json").strip().lower()
            if fmt not in ("json", "html", "csv"):
                self._send_json({"ok": False, "error": "Unsupported export format"}, 400)
                return
            report_type = body.get("reportType", "stats")
            wrapped_year = body.get("year")
            filter_game_id = (body.get("gameId") or "").strip()
            range_start = (body.get("rangeStart") or "").strip()
            range_end = (body.get("rangeEnd") or "").strip()
            save_path = ""
            if main_window:
                prefix = f"chronoplay_wrapped_{wrapped_year or datetime.now().year}" if report_type == "wrapped" else ("chronoplay_stats" if fmt == "html" else ("chronoplay_sessions" if fmt == "csv" else "chronoplay_export"))
                default_name = f"{prefix}_{datetime.now().strftime('%Y%m%d')}.{fmt}"
                if fmt == "json":
                    ft = ("JSON Files (*.json)",)
                elif fmt == "html":
                    ft = ("Shareable Web Page (*.html)",)
                else:
                    ft = ("CSV Spreadsheet (*.csv)",)
                res = main_window.create_file_dialog(webview.SAVE_DIALOG, save_filename=default_name, file_types=ft)
                if res:
                    save_path = res[0] if isinstance(res, (list, tuple)) else res
            else:
                req_path = (body.get("savePath") or "").strip()
                if req_path and os.path.splitext(req_path)[1].lower() == f".{fmt}" and os.path.isdir(os.path.dirname(os.path.abspath(req_path))):
                    save_path = req_path
            if save_path:
                with state_lock:
                    data = copy.deepcopy(load_data())
                if fmt == "json":
                    if report_type == "sessions":
                        export_sessions = _sanitize_sessions_list(data.get("sessions") or [])
                        if filter_game_id:
                            export_sessions = [s for s in export_sessions if s.get("gameId") == filter_game_id]
                        with open(save_path, "w", encoding="utf-8") as f:
                            json.dump({"exportedAt": datetime.now(timezone.utc).isoformat(), "sessions": export_sessions}, f, indent=2)
                    else:
                        with open(save_path, "w", encoding="utf-8") as f:
                            json.dump(data, f, indent=2)
                elif fmt == "html":
                    html_report = generate_wrapped_html(data, wrapped_year) if report_type == "wrapped" else generate_shareable_stats_html(data)
                    with open(save_path, "w", encoding="utf-8") as f:
                        f.write(html_report)
                else:
                    def _csv_cell(v):
                        txt = str(v if v is not None else "")
                        return "'" + txt if txt[:1] in ("=", "+", "-", "@", "\t", "\r") else txt

                    game_lookup = {g["id"]: g["title"] for g in data["games"]}
                    sessions_to_export = _sanitize_sessions_list(data.get("sessions") or [])
                    rs_dt = _parse_iso_dt(range_start + "T00:00:00") if range_start else None
                    re_dt = _parse_iso_dt(range_end + "T23:59:59") if range_end else None
                    with open(save_path, "w", newline="", encoding="utf-8") as f:
                        writer = csv.writer(f)
                        writer.writerow(["Session ID", "Game Title", "Start Time (UTC)", "End Time (UTC)", "Duration (Seconds)", "Duration (Hours)", "Type"])
                        for s in sessions_to_export:
                            if filter_game_id and s.get("gameId") != filter_game_id:
                                continue
                            s_dt = _parse_iso_dt(s.get("startTime"))
                            if rs_dt and s_dt and s_dt.timestamp() < rs_dt.timestamp():
                                continue
                            if re_dt and s_dt and s_dt.timestamp() > re_dt.timestamp():
                                continue
                            secs = s.get("durationSeconds", 0)
                            writer.writerow([
                                _csv_cell(s.get("id", "")),
                                _csv_cell(game_lookup.get(s.get("gameId"), "Unknown")),
                                _csv_cell(s.get("startTime", "")),
                                _csv_cell(s.get("endTime", "")),
                                secs,
                                round(secs / 3600, 3),
                                _csv_cell(s.get("sessionType", "auto")),
                            ])
                self._send_json({"ok": True, "path": save_path})
            else:
                self._send_json({"ok": False})

        elif self.path == "/api/import-font":
            fpath = (body.get("path") or "").strip()
            if not fpath and main_window:
                res = main_window.create_file_dialog(
                    webview.OPEN_DIALOG,
                    file_types=("Font Files (*.ttf;*.otf;*.woff;*.woff2)", "All files (*.*)"),
                )
                if res:
                    fpath = res[0] if isinstance(res, (list, tuple)) else res
            if fpath and os.path.isfile(fpath):
                ext = os.path.splitext(fpath)[1].lower()
                if ext not in (".ttf", ".otf", ".woff", ".woff2"):
                    self._send_json({"ok": False, "error": "Unsupported font format. Use .ttf, .otf, .woff, or .woff2."})
                    return
                base = re.sub(r"[^A-Za-z0-9._-]+", "_", os.path.basename(fpath))
                dest = os.path.join(FONTS_DIR, base)
                if os.path.abspath(fpath) != os.path.abspath(dest):
                    shutil.copy2(fpath, dest)
                display_name = os.path.splitext(os.path.basename(fpath))[0].replace("_", " ").replace("-", " ").strip() or base
                with state_lock:
                    data = load_data()
                    s = data.setdefault("settings", {})
                    imported = [f for f in (s.get("importedFonts") or []) if f.get("file") != base]
                    imported.append({"name": display_name, "file": base})
                    s["importedFonts"] = imported
                    s["fontFamily"] = f"custom:{base}"
                    save_data(data)
                self._send_json({"ok": True, "font": {"name": display_name, "file": base}})
            else:
                self._send_json({"ok": False, "cancelled": True})

        elif self.path == "/api/delete-font":
            fname = os.path.basename((body.get("file") or "").strip())
            if fname:
                fpath = os.path.join(FONTS_DIR, fname)
                if os.path.isfile(fpath):
                    try:
                        os.remove(fpath)
                    except Exception:
                        pass
                with state_lock:
                    data = load_data()
                    s = data.setdefault("settings", {})
                    s["importedFonts"] = [f for f in (s.get("importedFonts") or []) if f.get("file") != fname]
                    if s.get("fontFamily") == f"custom:{fname}":
                        s["fontFamily"] = "system"
                    save_data(data)
            self._send_json({"ok": True})

        elif self.path == "/api/check-updates":
            game_id = (body.get("gameId") or "").strip() or None
            force = bool(body.get("force", True))
            res = check_game_updates(game_id=game_id, force=force)
            self._send_json({"ok": True, **res})

        elif self.path == "/api/exclude-updates":
            game_id = (body.get("gameId") or "").strip()
            excluded = bool(body.get("exclude", True))
            with state_lock:
                data = load_data()
                g = next((x for x in data["games"] if x["id"] == game_id), None)
                if not g:
                    self._send_json({"ok": False, "error": "Game not found"})
                    return
                g["excludeUpdates"] = excluded
                save_data(data)
            self._send_json({"ok": True, "excludeUpdates": excluded})

        elif self.path == "/api/storage-scan":
            summary = scan_library_storage()
            self._send_json({"ok": True, "storage": summary})

        elif self.path == "/api/set-install-dir":
            game_id = (body.get("gameId") or "").strip()
            folder = (body.get("installDir") or "").strip()
            if not folder and main_window:
                res = main_window.create_file_dialog(webview.FOLDER_DIALOG, allow_multiple=False)
                if res and len(res) > 0:
                    folder = res[0]
            if not folder:
                self._send_json({"ok": False, "cancelled": True})
                return
            with state_lock:
                data = load_data()
                g = next((x for x in data["games"] if x["id"] == game_id), None)
                if not g:
                    self._send_json({"ok": False, "error": "Game not found"})
                    return
                g["installDir"] = folder
                save_data(data)
            summary = scan_library_storage()
            self._send_json({"ok": True, "installDir": folder, "storage": summary})

        elif self.path == "/api/history-clear":
            event_ids = body.get("eventIds")
            with state_lock:
                data = load_data()
                push_undo("Clear game history", data)
                if isinstance(event_ids, list) and event_ids:
                    drop_set = set(str(x) for x in event_ids)
                    data["history"] = [e for e in (data.get("history") or []) if e.get("id") not in drop_set]
                else:
                    data["history"] = []
                save_data(data)
            self._send_json({"ok": True})

        elif self.path == "/api/history-export":
            fmt = (body.get("format") or "json").strip().lower()
            save_path = (body.get("savePath") or "").strip()
            if not save_path and main_window:
                default_name = f"chronoplay_history_{datetime.now().strftime('%Y%m%d')}.{fmt}"
                ft = ("CSV Spreadsheet (*.csv)",) if fmt == "csv" else ("JSON Files (*.json)",)
                res = main_window.create_file_dialog(webview.SAVE_DIALOG, save_filename=default_name, file_types=ft)
                if res:
                    save_path = res[0] if isinstance(res, (list, tuple)) else res
            if not save_path:
                self._send_json({"ok": False})
                return
            with state_lock:
                data = load_data()
                hist = list(data.get("history") or [])
            if fmt == "csv":
                with open(save_path, "w", newline="", encoding="utf-8") as f:
                    writer = csv.writer(f)
                    writer.writerow(["ID", "Timestamp (UTC)", "Event Type", "Game Title", "Details"])
                    for ev in hist:
                        writer.writerow([ev.get("id", ""), ev.get("timestamp", ""), ev.get("type", ""), ev.get("gameTitle", ""), ev.get("details", "")])
            else:
                with open(save_path, "w", encoding="utf-8") as f:
                    json.dump({"exportedAt": datetime.now(timezone.utc).isoformat(), "history": hist}, f, indent=2)
            self._send_json({"ok": True, "path": save_path})

        elif self.path == "/api/notifications-read":
            nid = (body.get("id") or "").strip()
            with state_lock:
                data = load_data()
                for n in data.get("notifications") or []:
                    if not nid or n.get("id") == nid:
                        n["read"] = True
                save_data(data)
            self._send_json({"ok": True})

        elif self.path == "/api/notifications-clear":
            with state_lock:
                data = load_data()
                data["notifications"] = []
                save_data(data)
            self._send_json({"ok": True})

        elif self.path == "/api/notifications-push":
            cat = (body.get("category") or "library").strip()
            title = (body.get("title") or "").strip()
            msg = (body.get("message") or "").strip()
            gid = (body.get("gameId") or "").strip()
            dedup = (body.get("dedupKey") or "").strip()
            if not title:
                self._send_json({"ok": False})
                return
            with state_lock:
                data = load_data()
                pushed = push_notification(data, cat, title, msg, game_id=gid, dedup_key=dedup)
                if pushed:
                    save_data(data)
            self._send_json({"ok": True, "pushed": pushed})

        elif self.path == "/api/smart-collections":
            action = (body.get("action") or "save").strip()
            sc_obj = body.get("collection")
            sc_id = (body.get("id") or (sc_obj.get("id") if isinstance(sc_obj, dict) else "") or "").strip()
            with state_lock:
                data = load_data()
                cols = data.setdefault("smartCollections", [])
                if action == "delete":
                    push_undo("Delete smart collection", data)
                    data["smartCollections"] = [c for c in cols if c.get("id") != sc_id]
                    save_data(data)
                    self._send_json({"ok": True, "smartCollections": data["smartCollections"]})
                    return
                if not isinstance(sc_obj, dict) or not (sc_obj.get("name") or "").strip():
                    self._send_json({"ok": False, "error": "Smart collection name is required."})
                    return
                clean_rules = []
                for r in (sc_obj.get("rules") or []):
                    if isinstance(r, dict) and r.get("field") and r.get("op"):
                        clean_rules.append({"field": str(r["field"]), "op": str(r["op"]), "value": r.get("value", "")})
                entry = {
                    "id": sc_id or f"sc_{uuid.uuid4().hex[:8]}",
                    "name": str(sc_obj["name"]).strip(),
                    "icon": str(sc_obj.get("icon") or "⚡").strip()[:4],
                    "coverUrl": str(sc_obj.get("coverUrl") or "").strip(),
                    "logic": "OR" if str(sc_obj.get("logic") or "").upper() == "OR" else "AND",
                    "rules": clean_rules,
                }
                idx = next((i for i, c in enumerate(cols) if c.get("id") == entry["id"]), -1)
                if idx >= 0:
                    cols[idx] = entry
                else:
                    cols.append(entry)
                save_data(data)
            self._send_json({"ok": True, "collection": entry})

        elif self.path == "/api/profile":
            prof = body.get("profile")
            with state_lock:
                data = load_data()
                cur = data.setdefault("profile", {})
                if isinstance(prof, dict):
                    for k in ("name", "bio", "avatarUrl", "createdAt"):
                        if k in prof:
                            cur[k] = str(prof[k] or "").strip()
                    for lk in ("showcaseGames", "hiddenStats", "sectionOrder"):
                        if lk in prof and isinstance(prof[lk], list):
                            cur[lk] = [str(x) for x in prof[lk] if str(x).strip()]
                    if "exportPrefs" in prof:
                        cur["exportPrefs"] = _normalize_export_prefs(prof["exportPrefs"])
                    save_data(data)
            self._send_json({"ok": True, "profile": data["profile"]})

        elif self.path == "/api/profile-export-prepare":
            urls = body.get("urls") or []
            offline = bool((load_data().get("settings") or {}).get("offlineMode"))
            resolved = {}
            if isinstance(urls, list):
                for raw_u in urls[:16]:
                    u = str(raw_u or "").strip()
                    if not u:
                        continue
                    resolved[u] = _download_cached_asset(u, prefix="card", offline_only=offline)
            self._send_json({"ok": True, "resolved": resolved})

        elif self.path == "/api/profile-export-png":
            b64_data = str(body.get("pngBase64") or "").strip()
            if "," in b64_data:
                b64_data = b64_data.split(",", 1)[1]
            if not b64_data:
                self._send_json({"ok": False, "error": "Missing image payload"})
                return
            try:
                raw_bytes = base64.b64decode(b64_data)
            except Exception:
                self._send_json({"ok": False, "error": "Invalid image data"})
                return
            save_path = (body.get("savePath") or "").strip()
            if not save_path and main_window:
                res = main_window.create_file_dialog(
                    webview.SAVE_DIALOG,
                    save_filename=f"chronoplay_profile_card_{datetime.now().strftime('%Y%m%d')}.png",
                    file_types=("PNG Image (*.png)",),
                )
                if res:
                    save_path = res[0] if isinstance(res, (list, tuple)) else res
            if not save_path:
                self._send_json({"ok": False, "cancelled": True})
                return
            with open(save_path, "wb") as f:
                f.write(raw_bytes)
            self._send_json({"ok": True, "path": save_path, "bytes": len(raw_bytes)})

        elif self.path == "/api/profile-export":
            save_path = (body.get("savePath") or "").strip()
            ep_override = body.get("exportPrefs")
            if not save_path and main_window:
                res = main_window.create_file_dialog(webview.SAVE_DIALOG, save_filename=f"chronoplay_profile_{datetime.now().strftime('%Y%m%d')}.html", file_types=("Web Page (*.html)",))
                if res:
                    save_path = res[0] if isinstance(res, (list, tuple)) else res
            if not save_path:
                self._send_json({"ok": False, "cancelled": True})
                return
            with state_lock:
                data = load_data()
            html_out = generate_profile_card_html(data, ep_override=ep_override)
            with open(save_path, "w", encoding="utf-8") as f:
                f.write(html_out)
            self._send_json({"ok": True, "path": save_path})

        elif self.path == "/api/window-state":
            ws = body.get("windowState")
            with state_lock:
                data = load_data()
                data["windowState"] = _sanitize_window_bounds(ws)
                save_data(data)
            self._send_json({"ok": True, "windowState": data["windowState"]})

        elif self.path == "/api/reset-window-state":
            with state_lock:
                data = load_data()
                data["windowState"] = {"x": None, "y": None, "width": 1280, "height": 820, "maximized": False}
                data["settings"]["compactMode"] = False
                save_data(data)
            if main_window:
                try:
                    main_window.restore()
                    main_window.resize(1280, 820)
                except Exception:
                    pass
            self._send_json({"ok": True, "windowState": data["windowState"]})

        elif self.path == "/api/compact-mode":
            enabled = bool(body.get("enabled"))
            with state_lock:
                data = load_data()
                data["settings"]["compactMode"] = enabled
                save_data(data)
            if main_window:
                try:
                    if enabled:
                        capture_window_bounds()
                        main_window.resize(450, 740)
                    else:
                        ws = _sanitize_window_bounds(data.get("windowState"))
                        main_window.resize(ws["width"], ws["height"])
                except Exception:
                    pass
            self._send_json({"ok": True, "compactMode": enabled})

        elif self.path == "/api/perf-status":
            with state_lock:
                settings = (load_data().get("settings") or {})
            if not settings.get("enablePerfIntegration"):
                self._send_json({"ok": True, "enabled": False, "perf": None, "rtssRunning": False})
                return
            p = get_system_perf()
            rtss = get_rtss_fps() if settings.get("perfIncludeRtss", True) else {"rtssRunning": False, "fps": None}
            p["rtssRunning"] = rtss["rtssRunning"]
            p["fps"] = rtss["fps"]
            self._send_json({"ok": True, "enabled": True, "perf": p, "rtssRunning": rtss["rtssRunning"]})

        elif self.path == "/api/recommendation-action":
            action = (body.get("action") or "").strip()
            gid = (body.get("gameId") or "").strip()
            with state_lock:
                data = load_data()
                s = data.setdefault("settings", {})
                ex = list(s.get("recExcludedGames") or [])
                dis = list(s.get("recDismissedGames") or [])
                if action == "exclude" and gid and gid not in ex:
                    ex.append(gid)
                elif action == "dismiss" and gid and gid not in dis:
                    dis.append(gid)
                elif action == "reset":
                    ex, dis = [], []
                s["recExcludedGames"] = ex
                s["recDismissedGames"] = dis
                save_data(data)
            self._send_json({"ok": True})

        else:
            self._send_json({"ok": False, "error": "Unknown API endpoint"}, 404)

def _remove_game_by_id(data, game_id):
    target = next((g for g in data["games"] if g["id"] == game_id), None)
    if not target:
        return None
    data["games"] = [g for g in data["games"] if g["id"] != game_id]
    data["sessions"] = [s for s in data["sessions"] if s.get("gameId") != game_id]
    data["quickLaunch"] = [q for q in data.get("quickLaunch", []) if q != game_id]
    data["playNext"] = [p for p in data.get("playNext", []) if p != game_id]
    log_history_event(data, "game_removed", game_id, target.get("title", "Game"), "Removed from library")
    hp = (data.get("settings") or {}).get("homePrefs")
    if isinstance(hp, dict) and hp.get("featuredGameId") == game_id:
        hp["featuredGameId"] = ""

    exe_name = (target.get("exeName") or "").strip().lower()
    if exe_name and not any((g.get("exeName") or "").strip().lower() == exe_name for g in data["games"]):
        if exe_name in GAME_EXECUTABLES:
            GAME_EXECUTABLES.pop(exe_name, None)
            save_executables(GAME_EXECUTABLES)

    protected_assets = {(data.get("settings") or {}).get("customBg", "")}
    prof = data.get("profile") or {}
    protected_assets.add(prof.get("avatarUrl", ""))
    protected_assets.add(((prof.get("exportPrefs") or {}).get("customBgUrl") or ""))
    for g in data["games"]:
        protected_assets.update([g.get("logoUrl") or "", g.get("iconUrl") or "", g.get("bannerUrl") or ""])
        meta_g = g.get("metadata") or {}
        if meta_g.get("artLogoUrl"):
            protected_assets.add(meta_g.get("artLogoUrl"))
        for sh in (meta_g.get("screenshots") or []):
            if sh:
                protected_assets.add(sh)
    target_meta = target.get("metadata") or {}
    candidate_vals = [target.get("logoUrl") or "", target.get("iconUrl") or "", target.get("bannerUrl") or "", target_meta.get("artLogoUrl") or ""]
    candidate_vals.extend(target_meta.get("screenshots") or [])
    for val in candidate_vals:
        if val.startswith("/assets/") and val not in protected_assets:
            fpath = os.path.join(ASSETS_DIR, os.path.basename(val))
            if os.path.isfile(fpath):
                try:
                    os.remove(fpath)
                except Exception:
                    pass

    game_vault = os.path.join(VAULT_DIR, game_id)
    if os.path.exists(game_vault):
        shutil.rmtree(game_vault, ignore_errors=True)

    if live_status.get("activeGame") and live_status["activeGame"].get("id") == game_id:
        live_status["activeGame"] = None
        live_status["activeExe"] = None
        live_status["isPaused"] = False
        live_status["currentSessionSeconds"] = 0
    return target

def set_windows_startup(enabled):
    run_key = r"Software\Microsoft\Windows\CurrentVersion\Run"
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, run_key, 0, winreg.KEY_SET_VALUE) as key:
            if enabled:
                if getattr(sys, "frozen", False):
                    cmd = f'"{sys.executable}"'
                else:
                    cmd = f'"{sys.executable}" "{os.path.abspath(__file__)}"'
                winreg.SetValueEx(key, "ChronoPlay", 0, winreg.REG_SZ, cmd)
            else:
                try:
                    winreg.DeleteValue(key, "ChronoPlay")
                except FileNotFoundError:
                    pass
        return True, ""
    except Exception as e:
        return False, str(e)

_tray_hwnd = None
_tray_thread = None
_force_exit = False
WM_TRAYICON = win32con.WM_USER + 20

def _tray_wnd_proc(hwnd, msg, wparam, lparam):
    if msg == WM_TRAYICON:
        if lparam in (win32con.WM_LBUTTONDBLCLK, win32con.WM_LBUTTONUP):
            if main_window:
                main_window.show()
                main_window.restore()
        elif lparam == win32con.WM_RBUTTONUP:
            menu = win32gui.CreatePopupMenu()
            win32gui.AppendMenu(menu, win32con.MF_STRING, 1001, "Open ChronoPlay")
            win32gui.AppendMenu(menu, win32con.MF_STRING, 1002, "Exit ChronoPlay")
            pos = win32gui.GetCursorPos()
            win32gui.SetForegroundWindow(hwnd)
            cmd = win32gui.TrackPopupMenu(
                menu,
                win32con.TPM_LEFTALIGN | win32con.TPM_RETURNCMD,
                pos[0],
                pos[1],
                0,
                hwnd,
                None,
            )
            win32gui.DestroyMenu(menu)
            if cmd == 1001 and main_window:
                main_window.show()
                main_window.restore()
            elif cmd == 1002:
                global _force_exit
                _force_exit = True
                capture_window_bounds()
                flush_active_session()
                remove_tray_icon()
                if main_window:
                    try:
                        main_window.destroy()
                    except Exception:
                        pass
                os._exit(0)
    elif msg == win32con.WM_DESTROY:
        remove_tray_icon()
    return win32gui.DefWindowProc(hwnd, msg, wparam, lparam)

def ensure_tray_icon():
    global _tray_hwnd, _tray_thread
    if _tray_hwnd:
        return
    def _run_tray():
        global _tray_hwnd
        try:
            wc = win32gui.WNDCLASS()
            wc.hInstance = win32api.GetModuleHandle(None)
            wc.lpszClassName = f"ChronoPlayTray_{uuid.uuid4().hex[:6]}"
            wc.lpfnWndProc = _tray_wnd_proc
            class_atom = win32gui.RegisterClass(wc)
            hwnd = win32gui.CreateWindow(class_atom, "ChronoPlayTray", 0, 0, 0, 0, 0, 0, 0, wc.hInstance, None)
            _tray_hwnd = hwnd
            if os.path.isfile(APP_ICON_ICO):
                hicon = win32gui.LoadImage(0, APP_ICON_ICO, win32con.IMAGE_ICON, 16, 16, win32con.LR_LOADFROMFILE)
            else:
                hicon = 0
            if not hicon:
                hicon = win32gui.LoadIcon(0, win32con.IDI_APPLICATION)
            win32gui.Shell_NotifyIcon(
                win32gui.NIM_ADD,
                (hwnd, 0, win32gui.NIF_ICON | win32gui.NIF_MESSAGE | win32gui.NIF_TIP, WM_TRAYICON, hicon, "ChronoPlay PC"),
            )
            win32gui.PumpMessages()
        except Exception:
            pass
    _tray_thread = threading.Thread(target=_run_tray, daemon=True)
    _tray_thread.start()

def remove_tray_icon():
    global _tray_hwnd
    if _tray_hwnd:
        try:
            win32gui.Shell_NotifyIcon(win32gui.NIM_DELETE, (_tray_hwnd, 0))
            win32gui.DestroyWindow(_tray_hwnd)
        except Exception:
            pass
        _tray_hwnd = None

def on_dom_drop(event):
    files = (event.get("dataTransfer") or {}).get("files") or []
    added_titles = []
    with state_lock:
        snap_settings = dict(load_data().get("settings") or {})
    for f in files:
        full_path = f.get("pywebviewFullPath") or ""
        if not full_path or not full_path.lower().endswith(".exe") or not os.path.isfile(full_path):
            continue
        exe_name = os.path.basename(full_path).lower()
        stem = os.path.splitext(os.path.basename(full_path))[0]
        clean_title = stem.replace("_", " ").replace("-", " ").title()
        pref = _prefetch_online_metadata(snap_settings, clean_title, exe_path=full_path, exe_name=exe_name)
        with state_lock:
            GAME_EXECUTABLES[exe_name] = {"title": clean_title, "launchPath": full_path}
            save_executables(GAME_EXECUTABLES)
            data = load_data()
            get_or_create_game(data, clean_title, exe_name, full_path, prefetched=pref)
        added_titles.append(clean_title)
    if main_window and added_titles:
        msg = f"Added {', '.join(added_titles)}!"
        main_window.evaluate_js(f"showToast({json.dumps(msg)}); refresh();")
    elif main_window:
        main_window.evaluate_js("showToast('Drop a .exe file to add a game.');")

def capture_window_bounds():
    """Persist current window position, size, and maximized state safely (never saves minimized offscreen coords)."""
    if not main_window:
        return
    try:
        with state_lock:
            data = load_data()
            if (data.get("settings") or {}).get("compactMode"):
                return
            maximized = False
            try:
                if getattr(main_window, "native", None):
                    ws_enum = str(main_window.native.WindowState)
                    maximized = ("Maximized" in ws_enum)
                    if maximized:
                        # Save normal bounds if maximized so un-maximize stays valid
                        b = main_window.native.RestoreBounds
                        raw_ws = {"x": int(b.X), "y": int(b.Y), "width": int(b.Width), "height": int(b.Height), "maximized": True}
                    else:
                        raw_ws = {"x": int(main_window.x), "y": int(main_window.y), "width": int(main_window.width), "height": int(main_window.height), "maximized": False}
                else:
                    raw_ws = {"x": int(main_window.x), "y": int(main_window.y), "width": int(main_window.width), "height": int(main_window.height), "maximized": False}
                if raw_ws["width"] >= 380 and raw_ws["height"] >= 480:
                    data["windowState"] = _sanitize_window_bounds(raw_ws)
                    save_data(data)
            except Exception:
                pass
    except Exception:
        pass


def on_window_closing():
    capture_window_bounds()
    if _force_exit:
        flush_active_session()
        remove_tray_icon()
        return True
    try:
        data = load_data()
        if (data.get("settings") or {}).get("minimizeToTray"):
            ensure_tray_icon()
            if main_window:
                main_window.hide()
            return False
    except Exception:
        pass
    flush_active_session()
    remove_tray_icon()
    return True

class _DWM_MARGINS(ctypes.Structure):
    _fields_ = [
        ("cxLeftWidth", ctypes.c_int),
        ("cxRightWidth", ctypes.c_int),
        ("cyTopHeight", ctypes.c_int),
        ("cyBottomHeight", ctypes.c_int),
    ]

class _ACCENT_POLICY(ctypes.Structure):
    _fields_ = [
        ("AccentState", ctypes.c_int),
        ("AccentFlags", ctypes.c_int),
        ("GradientColor", ctypes.c_uint32),
        ("AnimationId", ctypes.c_int),
    ]

class _WINDOWCOMPOSITIONATTRIBDATA(ctypes.Structure):
    _fields_ = [
        ("Attribute", ctypes.c_int),
        ("Data", ctypes.POINTER(_ACCENT_POLICY)),
        ("SizeOfData", ctypes.c_size_t),
    ]

def apply_window_transparency(win, theme_name):
    """Toggle real Windows DWM Acrylic glass when using the transparent theme."""
    if not win or not getattr(win, "native", None):
        return
    try:
        form = win.native
        hwnd = int(form.Handle.ToInt32())
        is_trans = (theme_name == "transparent")
        dwmapi = ctypes.windll.dwmapi

        try:
            import clr
            clr.AddReference("System")
            clr.AddReference("System.Drawing")
            from System import Action
            import System.Drawing as SD

            def _set_bg():
                if is_trans:
                    form.BackColor = SD.Color.Black
                else:
                    hex_c = "#cbd2dd" if theme_name == "dimlight" else ("#ebedf0" if theme_name == "iphone" else "#060913")
                    form.BackColor = SD.ColorTranslator.FromHtml(hex_c)

            if form.InvokeRequired:
                form.Invoke(Action(_set_bg))
            else:
                _set_bg()
        except Exception:
            pass

        dwmapi.DwmSetWindowAttribute(hwnd, 2, ctypes.byref(ctypes.c_int(2)), 4)
        dwmapi.DwmSetWindowAttribute(hwnd, 33, ctypes.byref(ctypes.c_int(2)), 4)
        dark_val = 0 if theme_name in ("iphone", "dimlight") else 1
        dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(ctypes.c_int(dark_val)), 4)

        if is_trans:
            margins = _DWM_MARGINS(-1, -1, -1, -1)
            dwmapi.DwmExtendFrameIntoClientArea(hwnd, ctypes.byref(margins))
            res = dwmapi.DwmSetWindowAttribute(hwnd, 38, ctypes.byref(ctypes.c_int(3)), 4)
            if res != 0:
                accent = _ACCENT_POLICY(4, 2, 0x260C101C, 0)
                attr_data = _WINDOWCOMPOSITIONATTRIBDATA(19, ctypes.pointer(accent), ctypes.sizeof(accent))
                ctypes.windll.user32.SetWindowCompositionAttribute(hwnd, ctypes.byref(attr_data))
        else:
            dwmapi.DwmSetWindowAttribute(hwnd, 38, ctypes.byref(ctypes.c_int(1)), 4)
            margins = _DWM_MARGINS(1, 1, 1, 1)
            dwmapi.DwmExtendFrameIntoClientArea(hwnd, ctypes.byref(margins))
            try:
                accent = _ACCENT_POLICY(0, 0, 0, 0)
                attr_data = _WINDOWCOMPOSITIONATTRIBDATA(19, ctypes.pointer(accent), ctypes.sizeof(accent))
                ctypes.windll.user32.SetWindowCompositionAttribute(hwnd, ctypes.byref(attr_data))
            except Exception:
                pass
    except Exception:
        pass

def bind_window_events(win):
    try:
        win.events.closing += on_window_closing
        def _on_shown():
            d = load_data()
            apply_window_transparency(win, d.get("theme", "indigo"))
            if not (d.get("settings") or {}).get("compactMode") and (d.get("windowState") or {}).get("maximized"):
                try:
                    win.maximize()
                except Exception:
                    pass
            if (d.get("settings") or {}).get("autoCheckUpdates") and not (d.get("settings") or {}).get("offlineMode"):
                def _bg_upd():
                    try:
                        check_game_updates(force=False)
                    except Exception:
                        pass
                threading.Thread(target=_bg_upd, daemon=True).start()

        win.events.shown += _on_shown
        win.dom.document.events.drop += DOMEventHandler(on_dom_drop, True, True)
        apply_window_transparency(win, load_data().get("theme", "indigo"))
    except Exception:
        pass

_http_server = None

def init_http_server():
    global _http_server, PORT
    ThreadingHTTPServer.allow_reuse_address = True
    try:
        _http_server = ThreadingHTTPServer(("127.0.0.1", PORT), RequestHandler)
    except OSError:
        _http_server = ThreadingHTTPServer(("127.0.0.1", 0), RequestHandler)
        PORT = _http_server.server_port
    return _http_server

def start_server():
    srv = _http_server or init_http_server()
    srv.serve_forever()

if __name__ == "__main__":
    init_http_server()
    threading.Thread(target=tracker_loop, daemon=True).start()
    threading.Thread(target=start_server, daemon=True).start()

    init_data = load_data()
    initial_theme = init_data.get("theme", "indigo")
    init_settings = init_data.get("settings") or {}
    ws = _sanitize_window_bounds(init_data.get("windowState"))
    is_compact = bool(init_settings.get("compactMode", False))
    win_kwargs = {
        "width": 450 if is_compact else ws["width"],
        "height": 740 if is_compact else ws["height"],
        "min_size": (380, 520),
        "background_color": "#060913",
        "transparent": (initial_theme == "transparent"),
    }
    if not is_compact and ws.get("x") is not None and ws.get("y") is not None:
        win_kwargs["x"] = ws["x"]
        win_kwargs["y"] = ws["y"]

    main_window = webview.create_window(
        "ChronoPlay PC — Launcher, Scanner & Tracker",
        f"http://127.0.0.1:{PORT}",
        **win_kwargs,
    )
    webview.start(
        bind_window_events,
        main_window,
        icon=APP_ICON_ICO if os.path.isfile(APP_ICON_ICO) else None,
    )