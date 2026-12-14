# Salt ашиглан сүлжээний төхөөрөмжийн төлөвийг шалгах

Төслийн судалгааны ажлын эх код: «Salt ашиглан сүлжээний төхөөрөмжийн тохиргоо,
үзүүлэлт, протоколуудын болон интерфейсүүдийн төлөвийг шалгах»
(Э.Дэлгэрмөрөн, МУИС, МТЭС, ЭХИТ, 2026).

Систем нь 4 router, 2 switch-ээс бүрдэх Cisco IOS XE (IOL 17.18.2) лабораторийн
интерфейс, протокол (OSPF, BGP, DHCP, LLDP, VLAN, trunk) болон аюулгүй байдлын
10 хяналтыг Salt + NAPALM-аар автоматаар шалгаж, Salt scheduler-ээр 2 минут тутам
ажиллана. Аюулгүй байдлын шалгалтыг харьцуулах зорилгоор Ansible-аар мөн хэрэгжүүлсэн.

> **Анхааруулга.** Энэ репозиторид байгаа нууц үгүүд (`admin/admin`, OSPF MD5
> түлхүүр, SNMPv3 нууц үг) нь зөвхөн компьютер дээрх Docker дотор ажилладаг,
> гаднаас хандах боломжгүй туршилтын лабораторид зориулагдсан. Эдгээрийг бодит
> сүлжээнд хэзээ ч бүү ашигла. Бодит орчинд нууц үгийг Pillar-д шифрлэж
> (жишээ нь GPG renderer) эсвэл нууц үгийн сангаас уншдаг болгох хэрэгтэй.

## Бүтэц

| Хавтас / файл | Агуулга |
|---|---|
| `salt-lab.clab.yml` | containerlab топологи (salt, r1–r4, sw1, sw2) |
| `configs/` | Төхөөрөмж бүрийн эхний тохиргоо (`.partial.cfg`) |
| `pillar/` | Proxy minion-уудын холболтын мэдээлэл |
| `salt/master`, `salt/proxy` | Salt master (runner, scheduler) ба proxy тохиргоо |
| `salt/_runners/netcheck.py` | Гурван шалгалтыг ажиллуулж `history.log`-д бичих runner |
| `validate/<dev>.yml` | Интерфейсийн зорилтот төлөв (NAPALM compliance report) |
| `validate/protocols.yml` | Протоколын зорилтот төлөв |
| `validate/security.yml` | Аюулгүй байдлын 10 хяналт (Salt ба Ansible хамтдаа ашиглана) |
| `validate/security_baseline*.cfg` | Стандарт тохиргоо (router, switch) |
| `validate/proto/<dev>.cfg` | LLDP, OSPF MD5, BGP, DHCP-ийн нэмэлт тохиргоо |
| `scripts/check_interfaces.py` | Интерфейсийн шалгалт |
| `scripts/check_protocols.py` | Протоколын шалгалт |
| `scripts/check_security.py` | Аюулгүй байдлын шалгалт (Salt) |
| `scripts/apply_protocols.sh` | Протоколын тохиргоог бүх төхөөрөмжид хэрэгжүүлэх |
| `scripts/bench.sh` | Salt ба Ansible-ийн хугацааг хэмжих |
| `ansible/` | Ansible inventory, тохиргоо, `security_check.yml` playbook |
| `Dockerfile` | Salt 3006 + NAPALM + Ansible контейнерийн image |

## Ажиллуулах

```bash
docker build -t salt-lab:latest .
containerlab deploy -t salt-lab.clab.yml
docker exec -it clab-salt-lab-salt bash
salt-master -d; for d in r1 r2 r3 r4 sw1 sw2; do salt-proxy --proxyid=$d -d; done
sleep 60; salt-key -A -y; salt '*' test.ping
bash /opt/scripts/apply_protocols.sh
python3 /opt/scripts/check_interfaces.py
python3 /opt/scripts/check_protocols.py
python3 /opt/scripts/check_security.py
```

Cisco IOL image (`vrnetlab/cisco_iol:17.18.02`, `vrnetlab/cisco_iol:l2-17.18.02`)
нь лицензтэй тул энэ репозиторид ороогүй. Түүнийг CML Free-ийн refplat ISO-оос
vrnetlab-аар бэлтгэнэ.
