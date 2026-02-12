# Curve Pool Full Report

Generated at: 2026-02-12T18:26:01+00:00
RPC: https://ethereum.publicnode.com
Snapshot block: 24442469 (2026-02-12T18:25:35+00:00)

## Pool

Address: 0xbEbc44782C7dB0a1A60Cb6fe97d0b483032FF1C7
Curve API name: Curve.fi DAI/USDC/USDT
Curve API symbol: 3Crv
Curve API isMetaPool: False
Curve API lpTokenAddress: 0x6c3F90f043a72FA612cbac8115EE7e52BDe6E490
Curve API gaugeAddress: 0xbfcf63294ad7105dea65aa58f8ae5be2d9d0952a
Deployer: 0xbabe61887f1de2713c6f97e567623453d3c79f67 (via Etherscan)
Creation tx: 0x20793bbf260912aae189d5d261ff003c9b9166da8191d8f9d63ff1c7722f3ac6
Deploy block: 10809473 (2020-09-06T17:56:18+00:00)
Etherscan code: https://etherscan.io/address/0xbEbc44782C7dB0a1A60Cb6fe97d0b483032FF1C7#code
Contract name (Etherscan): Vyper_contract
Compiler: vyper:0.2.4
Optimization: N/A
Runtime bytecode size: 21199 bytes
Runtime bytecode keccak256: 0x954a1e212c557c85043985931498ffa3e2fcbe7dfe9cd61513f36eb47d6f4dfc
Runtime bytecode sha256: eb09f8e03f107e5355ad85ec428609a1d8cb47bc30509c80455a2c8a108cac0d
Creation bytecode size: 21967 bytes
Creation bytecode keccak256: 0xc1d176d02be6e575ab5d85f515f4f90ce90a18b8996ab7ad1b2e9a8891693840
Creation bytecode sha256: 1d4bfcca738319fb210c0d19c0be9a1ae417080a21cd0b0fa8c81d42750cd295
Constructor args hex: 0000000000000000000000006e8f6d1da6232d5e40b0b8758a0145d6c5123eb70000000000000000000000006b175474e89094c44da98b954eedeac495271d0f000000000000000000000000a0b86991c6218b36c1d19d4a2e9eb0ce3606eb48000000000000000000000000dac17f958d2ee523a2206206994597c13d831ec70000000000000000000000006c3f90f043a72fa612cbac8115ee7e52bde6e490000000000000000000000000000000000000000000000000000000000000006400000000000000000000000000000000000000000000000000000000003d09000000000000000000000000000000000000000000000000000000000000000000

### On-Chain Parameters

A(): 4000
initial_A(): 5000
future_A(): 4000
initial_A_time(): 1751893283 (2025-07-07T13:01:23+00:00)
future_A_time(): 1752497111 (2025-07-14T12:45:11+00:00)

fee(): 1500000 (fraction=0.00015)
admin_fee(): 10000000000 (fraction=1.0)
future_fee(): 1500000 (fraction=0.00015)
future_admin_fee(): 10000000000 (fraction=1.0)
admin_actions_deadline(): 0
transfer_ownership_deadline(): 0

owner(): 0xecb456ea5365865ebab8a2661b0c503410e9b347
future_owner(): 0xecb456ea5365865ebab8a2661b0c503410e9b347

get_virtual_price(): 1039823717083878706 (scaled=1.0398237170838787)

### Non-Public Kill Switch (Storage)

is_killed (slot 15): 0
kill_deadline (slot 16): 1604598978 (2020-11-05T17:56:18+00:00)
Note: kill_deadline is long past, so kill_me() should be permanently disabled.

### Coins And Balances

- index 0: DAI (0x6b175474e89094c44da98b954eedeac495271d0f)
  - decimals: 18
  - real balance: 32786676150005523359496388 (32786676.150005523)
  - internal balances[i]: 32785768465045021552819914 (32785768.46504502)
  - admin_balances(i): 907684960501806676474 (907.6849605018067)
- index 1: USDC (0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48)
  - decimals: 6
  - real balance: 30809733854840 (30809733.85484)
  - internal balances[i]: 30806802929000 (30806802.929)
  - admin_balances(i): 2930925840 (2930.92584)
- index 2: USDT (0xdac17f958d2ee523a2206206994597c13d831ec7)
  - decimals: 6
  - real balance: 98778501254584 (98778501.254584)
  - internal balances[i]: 98774872891599 (98774872.891599)
  - admin_balances(i): 3628362985 (3628.362985)

### TVL (On-Chain Scan)

TVL (USD): 162302187.40
- DAI: amount=3.27867e+07 price=0.99984 value=32781430.28 (chainlink:DAI/USD)
- USDC: amount=3.08097e+07 price=0.99983 value=30804496.20 (chainlink:USDC/USD)
- USDT: amount=9.87785e+07 price=0.99937 value=98716260.92 (chainlink:USDT/USD)

### Chainlink Feeds Used

- ETH/USD: 0x5f4eC3Df9cbd43714FE2740f5E3616155c5b8419 price=1903.50618285 updatedAt=2026-02-12T18:20:35+00:00
- DAI/USD: 0xAed0c38402a5d19df6E4c03F4E2DceD6e29c1ee9 price=0.99984 updatedAt=2026-02-12T18:14:59+00:00
- USDC/USD: 0x8fFfFfd4AfB6115b954Bd326cbe7B4BA576818f6 price=0.99983 updatedAt=2026-02-12T08:00:47+00:00
- USDT/USD: 0x3E7d1eAB13ad0104d2750B8863b489D65364e32D price=0.9993699 updatedAt=2026-02-12T18:25:35+00:00

### ABI Summary (Pool)

Functions: 38
Events: 11
Has constructor: True

Functions (signature -> selector):
- A() -> 0xf446c1d0 [view]
- add_liquidity(uint256[3],uint256) -> 0x4515cef3 [nonpayable]
- admin_actions_deadline() -> 0x405e28f8 [view]
- admin_balances(uint256) -> 0xe2e7d264 [view]
- admin_fee() -> 0xfee3f7f9 [view]
- apply_new_fee() -> 0x4f12fe97 [nonpayable]
- apply_transfer_ownership() -> 0x6a1c05ae [nonpayable]
- balances(uint256) -> 0x4903b0d1 [view]
- calc_token_amount(uint256[3],bool) -> 0x3883e119 [view]
- calc_withdraw_one_coin(uint256,int128) -> 0xcc2b27d7 [view]
- coins(uint256) -> 0xc6610657 [view]
- commit_new_fee(uint256,uint256) -> 0x5b5a1467 [nonpayable]
- commit_transfer_ownership(address) -> 0x6b441a40 [nonpayable]
- donate_admin_fees() -> 0x524c3901 [nonpayable]
- exchange(int128,int128,uint256,uint256) -> 0x3df02124 [nonpayable]
- fee() -> 0xddca3f43 [view]
- future_A() -> 0xb4b577ad [view]
- future_A_time() -> 0x14052288 [view]
- future_admin_fee() -> 0xe3824462 [view]
- future_fee() -> 0x58680d0b [view]
- future_owner() -> 0x1ec0cdc1 [view]
- get_dy(int128,int128,uint256) -> 0x5e0d443f [view]
- get_dy_underlying(int128,int128,uint256) -> 0x07211ef7 [view]
- get_virtual_price() -> 0xbb7b8b80 [view]
- initial_A() -> 0x5409491a [view]
- initial_A_time() -> 0x2081066c [view]
- kill_me() -> 0xe3698853 [nonpayable]
- owner() -> 0x8da5cb5b [view]
- ramp_A(uint256,uint256) -> 0x3c157e64 [nonpayable]
- remove_liquidity(uint256,uint256[3]) -> 0xecb586a5 [nonpayable]
- remove_liquidity_imbalance(uint256[3],uint256) -> 0x9fdaea0c [nonpayable]
- remove_liquidity_one_coin(uint256,int128,uint256) -> 0x1a4d01d2 [nonpayable]
- revert_new_parameters() -> 0x226840fb [nonpayable]
- revert_transfer_ownership() -> 0x86fbf193 [nonpayable]
- stop_ramp_A() -> 0x551a6588 [nonpayable]
- transfer_ownership_deadline() -> 0xe0a0b586 [view]
- unkill_me() -> 0x3046f972 [nonpayable]
- withdraw_admin_fees() -> 0x30c54085 [nonpayable]

Events (signature -> topic0):
- AddLiquidity(address,uint256[3],uint256[3],uint256,uint256) -> 0x423f6495a08fc652425cf4ed0d1f9e37e571d9b9529b1c1c23cce780b2e7df0d indexed=['provider']
- CommitNewAdmin(uint256,address) -> 0x181aa3aa17d4cbf99265dd4443eba009433d3cde79d60164fde1d1a192beb935 indexed=['deadline', 'admin']
- CommitNewFee(uint256,uint256,uint256) -> 0x351fc5da2fbf480f2225debf3664a4bc90fa9923743aad58b4603f648e931fe0 indexed=['deadline']
- NewAdmin(address) -> 0x71614071b88dee5e0b2ae578a9dd7b2ebbe9ae832ba419dc0242cd065a290b6c indexed=['admin']
- NewFee(uint256,uint256) -> 0xbe12859b636aed607d5230b2cc2711f68d70e51060e6cca1f575ef5d2fcc95d1 indexed=[]
- RampA(uint256,uint256,uint256,uint256) -> 0xa2b71ec6df949300b59aab36b55e189697b750119dd349fcfa8c0f779e83c254 indexed=[]
- RemoveLiquidity(address,uint256[3],uint256[3],uint256) -> 0xa49d4cf02656aebf8c771f5a8585638a2a15ee6c97cf7205d4208ed7c1df252d indexed=['provider']
- RemoveLiquidityImbalance(address,uint256[3],uint256[3],uint256,uint256) -> 0x173599dbf9c6ca6f7c3b590df07ae98a45d74ff54065505141e7de6c46a624c2 indexed=['provider']
- RemoveLiquidityOne(address,uint256,uint256) -> 0x9e96dd3b997a2a257eec4df9bb6eaf626e206df5f543bd963682d143300be310 indexed=['provider']
- StopRampA(uint256,uint256) -> 0x46e22fb3709ad289f62ce63d469248536dbc78d82b84a3d7e74ad606dc201938 indexed=[]
- TokenExchange(address,int128,uint256,int128,uint256) -> 0x8b3e96f2b889fa771c53c981b40daf005f63f637f1869f707052d15a3dd97140 indexed=['buyer']

### Constructor Args (Pool)

args_hex: 0000000000000000000000006e8f6d1da6232d5e40b0b8758a0145d6c5123eb70000000000000000000000006b175474e89094c44da98b954eedeac495271d0f000000000000000000000000a0b86991c6218b36c1d19d4a2e9eb0ce3606eb48000000000000000000000000dac17f958d2ee523a2206206994597c13d831ec70000000000000000000000006c3f90f043a72fa612cbac8115ee7e52bde6e490000000000000000000000000000000000000000000000000000000000000006400000000000000000000000000000000000000000000000000000000003d09000000000000000000000000000000000000000000000000000000000000000000
- _owner (address): 0x6e8f6d1da6232d5e40b0b8758a0145d6c5123eb7
- _coins (address[3]): ('0x6b175474e89094c44da98b954eedeac495271d0f', '0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48', '0xdac17f958d2ee523a2206206994597c13d831ec7')
- _pool_token (address): 0x6c3f90f043a72fa612cbac8115ee7e52bde6e490
- _A (uint256): 100
- _fee (uint256): 4000000
- _admin_fee (uint256): 0

### Files

Full JSON: data/full/curve_fi_dai_usdc_usdt__0xbebc44782c7db0a1a60cb6fe97d0b483032ff1c7/FULL_INFO.json
Pool source: data/full/curve_fi_dai_usdc_usdt__0xbebc44782c7db0a1a60cb6fe97d0b483032ff1c7/pool/source/vyper_contract__0xbebc44782c7db0a1a60cb6fe97d0b483032ff1c7.vy
Pool ABI: data/full/curve_fi_dai_usdc_usdt__0xbebc44782c7db0a1a60cb6fe97d0b483032ff1c7/pool/abi/abi__0xbebc44782c7db0a1a60cb6fe97d0b483032ff1c7.json
Pool Etherscan metadata: data/full/curve_fi_dai_usdc_usdt__0xbebc44782c7db0a1a60cb6fe97d0b483032ff1c7/pool/etherscan.json
Pool deploy metadata: data/full/curve_fi_dai_usdc_usdt__0xbebc44782c7db0a1a60cb6fe97d0b483032ff1c7/pool/deploy.json
LP token source: data/full/curve_fi_dai_usdc_usdt__0xbebc44782c7db0a1a60cb6fe97d0b483032ff1c7/lp_token/source/vyper_contract__0x6c3f90f043a72fa612cbac8115ee7e52bde6e490.vy
LP token ABI: data/full/curve_fi_dai_usdc_usdt__0xbebc44782c7db0a1a60cb6fe97d0b483032ff1c7/lp_token/abi/abi__0x6c3f90f043a72fa612cbac8115ee7e52bde6e490.json
LP token Etherscan metadata: data/full/curve_fi_dai_usdc_usdt__0xbebc44782c7db0a1a60cb6fe97d0b483032ff1c7/lp_token/etherscan.json
LP token deploy metadata: data/full/curve_fi_dai_usdc_usdt__0xbebc44782c7db0a1a60cb6fe97d0b483032ff1c7/lp_token/deploy.json
LP token state: data/full/curve_fi_dai_usdc_usdt__0xbebc44782c7db0a1a60cb6fe97d0b483032ff1c7/lp_token/state.json
Gauge source: data/full/curve_fi_dai_usdc_usdt__0xbebc44782c7db0a1a60cb6fe97d0b483032ff1c7/gauge

## LP Token (3Crv)

Address: 0x6c3f90f043a72fa612cbac8115ee7e52bde6e490
Etherscan code: https://etherscan.io/address/0x6c3f90f043a72fa612cbac8115ee7e52bde6e490#code
Compiler: vyper:0.2.4
Runtime bytecode size: 2276 bytes
Runtime bytecode keccak256: 0xb731b7a9a74c6c60d715f0c791d663f1530743a48337e7fab9cf3481afdd9feb
Runtime bytecode sha256: bb95e5787fa843002128fbe09575a115700650f4bca6efb51e70da316497438f
Creation bytecode size: 3151 bytes
Creation bytecode keccak256: 0x9d5d2de0e34ec70a671caddd749fe24d6cbd5bcc98495a4fc61d78b40a9cf0f0
Creation bytecode sha256: 3513bb0499b965656d8cefc21ba992b4caf13a522ea25fd676f2776c8da0d14f
Constructor args hex: 000000000000000000000000000000000000000000000000000000000000008000000000000000000000000000000000000000000000000000000000000000c000000000000000000000000000000000000000000000000000000000000000120000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000001643757276652e6669204441492f555344432f555344540000000000000000000000000000000000000000000000000000000000000000000000000000000000043343727600000000000000000000000000000000000000000000000000000000
name(): Curve.fi DAI/USDC/USDT
symbol(): 3Crv
decimals(): 18
totalSupply(): 156141347920564412287319491
minter(): 0xbebc44782c7db0a1a60cb6fe97d0b483032ff1c7 (storage_slot:6)

### ABI Summary (LP Token)

Functions: 13
Events: 2
Has constructor: True

Functions (signature -> selector):
- allowance(address,address) -> 0xdd62ed3e [view]
- approve(address,uint256) -> 0x095ea7b3 [nonpayable]
- balanceOf(address) -> 0x70a08231 [view]
- burnFrom(address,uint256) -> 0x79cc6790 [nonpayable]
- decimals() -> 0x313ce567 [view]
- mint(address,uint256) -> 0x40c10f19 [nonpayable]
- name() -> 0x06fdde03 [view]
- set_minter(address) -> 0x1652e9fc [nonpayable]
- set_name(string,string) -> 0xe1430e06 [nonpayable]
- symbol() -> 0x95d89b41 [view]
- totalSupply() -> 0x18160ddd [view]
- transfer(address,uint256) -> 0xa9059cbb [nonpayable]
- transferFrom(address,address,uint256) -> 0x23b872dd [nonpayable]

Events (signature -> topic0):
- Approval(address,address,uint256) -> 0x8c5be1e5ebec7d5bd14f71427d1e84f3dd0314c0f7b2291e5b200ac8c7c3b925 indexed=['_owner', '_spender']
- Transfer(address,address,uint256) -> 0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef indexed=['_from', '_to']

### Constructor Args (LP Token)

args_hex: 000000000000000000000000000000000000000000000000000000000000008000000000000000000000000000000000000000000000000000000000000000c000000000000000000000000000000000000000000000000000000000000000120000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000001643757276652e6669204441492f555344432f555344540000000000000000000000000000000000000000000000000000000000000000000000000000000000043343727600000000000000000000000000000000000000000000000000000000
- _name (string): Curve.fi DAI/USDC/USDT
- _symbol (string): 3Crv
- _decimals (uint256): 18
- _supply (uint256): 0

## Gauge

Address: 0xbfcf63294ad7105dea65aa58f8ae5be2d9d0952a
Etherscan code: https://etherscan.io/address/0xbfcf63294ad7105dea65aa58f8ae5be2d9d0952a#code
Compiler: vyper:0.2.4
Runtime bytecode size: 5592 bytes
Runtime bytecode keccak256: 0xe6db011add14173e6dcb0ae9b1b9676f9512e0228cab345c37dc66c722cbd091
Runtime bytecode sha256: e401f9024e8df36ae99556461ac2aee118e1d3337f26ae1fe0a7825b1df4dd6b
Creation bytecode size: 6262 bytes
Creation bytecode keccak256: 0x3f3fcaad511a9f48911b5900b9c217fa878d93cbcd2270d489b6a3be3db24f46
Creation bytecode sha256: 9acca25151fed0c43eb30e948f006315b075208eb0fc16c8d1c8ed406397cbb3
Constructor args hex: 0000000000000000000000006c3f90f043a72fa612cbac8115ee7e52bde6e490000000000000000000000000d061d61a4d941c39e5453435b6345dc261c2fce0
lp_token: 0x6c3f90f043a72fa612cbac8115ee7e52bde6e490
minter: 0xd061d61a4d941c39e5453435b6345dc261c2fce0
crv_token: 0xd533a949740bb3306d119cc777fa900ba034cd52
controller: 0x2f50d538606fa9edd2b11e2446beb18c9d5846bb
totalSupply: 21682813736370621812789828
working_supply: 9669458296540572730375178
inflation_rate: 3663926723928765860

Verified linkage:
- expected lp token: 0x6c3f90f043a72fa612cbac8115ee7e52bde6e490
- gauge lp token: 0x6c3f90f043a72fa612cbac8115ee7e52bde6e490

### ABI Summary (Gauge)

Functions: 26
Events: 3
Has constructor: True

Functions (signature -> selector):
- approved_to_deposit(address,address) -> 0xe1522536 [view]
- balanceOf(address) -> 0x70a08231 [view]
- claimable_tokens(address) -> 0x33134583 [nonpayable]
- controller() -> 0xf77c4791 [view]
- crv_token() -> 0x76d8b117 [view]
- deposit(uint256) -> 0xb6b55f25 [nonpayable]
- deposit(uint256,address) -> 0x6e553f65 [nonpayable]
- future_epoch_time() -> 0xbe5d1be9 [view]
- inflation_rate() -> 0x180692d0 [view]
- integrate_checkpoint() -> 0xd31f3f6d [view]
- integrate_checkpoint_of(address) -> 0x9bd324f2 [view]
- integrate_fraction(address) -> 0x09400707 [view]
- integrate_inv_supply(uint256) -> 0xfec8ee0c [view]
- integrate_inv_supply_of(address) -> 0xde263bfa [view]
- kick(address) -> 0x96c55175 [nonpayable]
- lp_token() -> 0x82c63066 [view]
- minter() -> 0x07546172 [view]
- period() -> 0xef78d4fd [view]
- period_timestamp(uint256) -> 0x7598108c [view]
- set_approve_deposit(address,bool) -> 0x1d2747d4 [nonpayable]
- totalSupply() -> 0x18160ddd [view]
- user_checkpoint(address) -> 0x4b820093 [nonpayable]
- voting_escrow() -> 0xdfe05031 [view]
- withdraw(uint256) -> 0x2e1a7d4d [nonpayable]
- working_balances(address) -> 0x13ecb1ca [view]
- working_supply() -> 0x17e28089 [view]

Events (signature -> topic0):
- Deposit(address,uint256) -> 0xe1fffcc4923d04b559f4d29a8bfc6cda04eb5b0d3c460751c2402c5c5cc9109c indexed=['provider']
- UpdateLiquidityLimit(address,uint256,uint256,uint256,uint256) -> 0x7ecd84343f76a23d2227290e0288da3251b045541698e575a5515af4f04197a3 indexed=[]
- Withdraw(address,uint256) -> 0x884edad9ce6fa2440d8a54cc123490eb96d2768479d49ff9c7366125a9424364 indexed=['provider']

### Constructor Args (Gauge)

args_hex: 0000000000000000000000006c3f90f043a72fa612cbac8115ee7e52bde6e490000000000000000000000000d061d61a4d941c39e5453435b6345dc261c2fce0
- lp_addr (address): 0x6c3f90f043a72fa612cbac8115ee7e52bde6e490
- _minter (address): 0xd061d61a4d941c39e5453435b6345dc261c2fce0

