# 抖店 / 千川接口清单（工作台客户端直连 · 已实测）

- 抖店（`fxg.jinritemai.com`）：收录 **146** 个，已验证可用 **120** 个
- 千川（`qianchuan.jinritemai.com`）：已验证去重 **155** 个（与抖店共用 `.jinritemai.com` 会话 Cookie）

> 本文件由 `doudian-agent docs`（或 `scripts/gen_api_md.py`）根据内置接口目录自动生成，不含任何账号 ID 或凭证信息。

调用方式：`GET https://fxg.jinritemai.com<路径>`（自动补充 `appid=1`），请求头携带抖店工作台解密出的 `.jinritemai.com` Cookie。

---

## 一、抖店后台接口（`fxg.jinritemai.com`）

### 商品（33 个）

| 接口路径 | 参考大小 | 顶层字段 |
|---|---:|---|
| `/product/tproduct/list?page=0&pageSize=50&draft_status=0` | 82KB | alerts、product_id、shop_id、name、product_url |
| `/product/tcomment/statistics` | 9KB | good_rate、compare_last、worst_count、worst_today_rise、worst_to_reply |
| `/product/tproduct/categoryOptionsN` | 8KB | id、name、parent_cid、level、enable |
| `/product/tproduct/getResource` | 6KB | id、token、name、seats |
| `/product_diagnose/tproduct/get_render_rule` | 1KB | optimization_cascate_filter |
| `/product/tproduct/downloadProductFields` | 1KB | field_code、field_name、mandatory |
| `/product_diagnose/tproduct/get_diagnose_task` | 1KB | product_num_total、product_num_finished、task_status、product_num_to_improve、product_num_to_improve_total |
| `/product_diagnose/tproduct/diagnose_filed_config` | 480B | ingredient_table、main_img_video、nutrition_table、pic、pic_3_to_4 |
| `/product/tcomment/getCommentGiftDetail` | 368B | has_created_activity、activity_status、activity_start_time、activity_product_count、activity_stats |
| `/product/tcomment/commentCRM` | 335B | switch_status、url、statistics、is_show |
| `/product/tproduct/canCreateGood` | 308B | can_create |
| `/product/tproduct/getShopShipDelayRule` | 295B | value、rule |
| `/product_diagnose/tproduct/get_prop_auto_opt_shop_benefit` | 218B | records、is_open_auto_opt |
| `/product/tproduct/material/imageTextVideo/getShopSubmitQuota` | 205B | all_quota、algorithm_submitted、product_submitted、display_algorithm_image_text、display_product_image_text |
| `/product_diagnose/tproduct/get_diagnose_quality_score_version` | 187B | is_new_quality_score_allow、is_show_new_diagnose_tool、quality_score_versions |
| `/product/tproduct/rectifyInfo` | 175B | is_shop_grant_auto_rectification、shop_can_auto_rectification、rectify_product_count |
| `/product/tproduct/aggsProductCount` | 161B | audit、draft、forbidden、onsale、sell_out_new |
| `/product_diagnose/tproduct/get_diagnose_recommend_product_pool` | 156B | total_recommend_product_num、total_product_num、recommend_product_tag |
| `/product_diagnose/tproduct/get_diagnose_optimized_tool` | 148B | important_quality_diagnose_tool、important_diagnose_tool_list |
| `/product/tcomment/checkOpenGptReply` | 125B | is_open、has_upgraded |
| `/product/tproduct/material/generateMaterialTraceId` | 123B | trace_id |
| `/product/tproduct/listBanner` | 111B | middlebar_tips、top_tips |
| `/product/tproduct/listTractionItems?tab=onSale` | 106B |  |
| `/product/tproduct/queryExcitation` | 100B | new_publish_product |
| `/product_diagnose/tproduct/get_title_seo_auto_opt_shop_status` | 84B | status |
| `/product/tcomment/commentIndexWarning` | 83B |  |
| `/product/tcomment/isInAllowList` | 82B |  |
| `/product/tcomment/commentList` | 81B |  |
| `/product/tcomment/getUnreplyNegativeCommentList` | 81B |  |
| `/product/tproduct/isShopAuthorize` | 77B |  |
| `/product/tproduct/count_channel_product` | 66B |  |
| `/product/tproduct/getProductGroupList?pageSize=100` | 66B |  |
| `/product/tproduct/isInAllowlist` | 65B |  |

### 其他（20 个）

| 接口路径 | 参考大小 | 顶层字段 |
|---|---:|---|
| `/api/shop/overview/data` | 2KB | metrics、period |
| `/doudian_pc/api/frontpage/getEnterAllianceInfo` | 1KB | is_enter_alliance、rules |
| `/doudian_pc/pc/api/strategy/navigation` | 987B | available_version、old_operating_authority、is_use_new、is_new_shop、version |
| `/api/content/shop/get_peer_operation_method_cards` | 959B | BaseResp、cardUrlList、code、msg |
| `/doudian/ai/search_config` | 716B | tab_list、experiment、web_search_config |
| `/doudian_pc/api/xdshop/get_enter_param` | 656B | shop_id、shop_name、shop_status、user_id、is_alliance |
| `/api/shop/overview/genre_and_channel/enums` | 432B | channels、genres |
| `/api/content/account/list` | 304B | avatarUrl、bindType、ecoScore、userId、userName |
| `/doudian/ai/get_banner_info` | 302B | banner_info、todo_info、hide_im_schema |
| `/doudian_pc/api/xdshop/get` | 247B | is_hour_arrived、is_banned、shop_type、account_type、account_child_type |
| `/api/video/account_shopping_cart_precheck` | 189B | bindNum、canBind、depositGray、depositPaid、displayAutoPost |
| `/doudian_pc/pc/api/strategy/switch_sign` | 140B | swith_sign |
| `/api/video/pre_check` | 127B | bindAccount、depositPaid、isGray |
| `/doudian/ai/get_async_task` | 97B | has_red_dot、is_waiting、completed_task_num |
| `/api/content/shop/is_target` | 87B | BaseResp、code、isTargetShop、msg |
| `/ecomauth/loginv1/session_check` | 85B | check_code |
| `/api/base_margin/get_margin_version` | 82B | margin_version |
| `/api/content/get_multi_group_ab` | 66B | BaseResp、code、msg |
| `/api/live/abtest/get` | 66B | BaseResp、code、msg |
| `/doudian/ai/common_suggest?biz_type=1&product_scene_id=14&suggest_biz_type=1` | 64B | code、msg |

### 店铺（20 个）

| 接口路径 | 参考大小 | 顶层字段 |
|---|---:|---|
| `/byteshop/menu/list/v2` | 407KB | menu_list、track_info |
| `/byteshop/menu/navigate` | 14KB | id、name、url、pid、status |
| `/shopuser/power/getHideGuideInfo` | 1KB | hideGuide、expressList |
| `/byteshop/helpdesk/check_version` | 1KB | hide_im_schema_gray、is_hide_help_desk_content、ai_gray_config、l4_config、suggest_ab_info_map |
| `/byteshop/window/commonConfig` | 823B | hit_configured_selected、configured_selected_material_sort、service_tmp_authorization、story_authorization、isv_authorization |
| `/byteshop/menu/helper` | 596B | id、name、menu_type、material_type、material_url |
| `/api/member/dashboard/get_shop_member_sales_activity_list` | 460B | code、msg、activity_list |
| `/byteshop/logininfo` | 209B | shop_id、shop_name、toutiao_id、is_sub_account、sub_toutiao_id |
| `/byteshop/helpdesk/get_rec_content` | 208B | active_code、show_type、head_info、rec_content、contact_button |
| `/shopuser/power/queryInGray` | 204B | array[9] |
| `/byteshop/home/strong_dep` | 202B | in_mini_menu_gray、in_menu_merge_gray、can_switch_menu、now_in_mini_menu、need_choose_reason |
| `/byteshop/shopuser/getAdminV2` | 123B | shop_charge_mobile、shop_charge_name |
| `/shopuser/power/searchTemplates` | 108B | list、total |
| `/byteshop/helpdesk/ai_switch_config` | 96B | has_im_exper、im_exper |
| `/shopuser/power/shareExpressList` | 93B | sendShareEbill、acceptShareEbill、validFlag |
| `/shopuser/support/queryTodayPopupTouch` | 91B | needPopup |
| `/byteshop/broadcast/getIMUnReplyCustomerNum` | 90B | un_replay_customer_num |
| `/api/live/content/check_shop_category_migrate` | 84B | BaseResp、code、is_migrate、msg |
| `/byteshop/helpdesk/get_new_unread_msg` | 73B | count |
| `/shopuser/power/getAnnouncement` | 29B |  |

### 流量罗盘（16 个）

| 接口路径 | 参考大小 | 顶层字段 |
|---|---:|---|
| `/compass_api/shop/mall/search_diagnosis/recommend_optimized_product_v2` | 46KB | extra、label_type_list、optimize_list、page_result、product_list |
| `/compass_api/shop/mall/dd_search/search_ad_module/card_list` | 6KB | module_data |
| `/compass_api/shop/mall/shop_rank/search_v2` | 6KB | module_data |
| `/compass_api/shop/mall/search_analysis/top_reach_task_card` | 3KB | module_data |
| `/compass_api/shop/mall/search_analysis/industry_words/doudian_rank_v3` | 2KB | module_data |
| `/compass_api/shop/mall/search_diagnosis/optimize_list` | 1KB | display_rank、factor_code_list、optimize_display、optimize_enum |
| `/compass_api/shop/mall/dd_search/after_watch/permission_v2` | 483B | audit_status、date_info、extra、is_30d_no_publish_item、is_bind |
| `/compass_api/config_center/category/cate_list?level=1` | 229B | msg、st |
| `/compass_api/shop/mall/search_diagnosis/product_label_list` | 226B | label_display、label_type |
| `/compass_api/shop/mall/dd_search/search_analysis/weekly_report_summary` | 187B | is_hide、pay_amt_incr、show_ucnt_incr |
| `/compass_api/shop/mall/dd_search/after_watch/video_cnt_v2` | 73B | msg、st、video_cnt |
| `/compass_api/shop/mall/search_diagnosis/permission` | 47B | is_permission |
| `/compass_api/shop/mall/dd_search/after_watch/default_tab` | 42B | default_tab |
| `/compass_api/config_center/page_metric` | 27B |  |
| `/compass_api/shop/mall/dd_search/search_analysis/optimize_effect_agg` | 27B |  |
| `/compass_api/shop/mall/dd_search/after_watch/benefit` | 17B | msg、st |

### 治理（7 个）

| 接口路径 | 参考大小 | 顶层字段 |
|---|---:|---|
| `/governance/shop/penalty/v2/enum_config` | 5KB | object_id_type、ticket_status、risk_status、violation_cash_status、exec_types |
| `/governance/shop/experiencescore/getOverviewV10` | 496B | category、industry_brand_type、has_data、score_type、done_info |
| `/governance/shop/penalty/v3/overview_data` | 414B | description、risk_pending、risk_all、risk_suggest、risk_first |
| `/governance/shop/penalty/get_violation_cash_info` | 222B | amount、late_penalty、frozen_ticket、repayment_ticket、late_repayment_ticket |
| `/governance/shop/experiencescore/getSubScoreMetricsV10` | 185B | shop_id、shop_name、category、shop_order_latest_30_cnt、begin_date |
| `/governance/shop/experiencescore/getVersionSwitchInfo` | 183B | switch_key、preview、switch、switch_logo、preview_date |
| `/governance/shop/experiencescore/getOrderOrRights` | 64B |  |

### 订单（7 个）

| 接口路径 | 参考大小 | 顶层字段 |
|---|---:|---|
| `/api/order/searchlist?order=desc&order_by=create_time&page=0&pageSize=50&source=shop_order_view_upgrade&tab=all` | 1923KB | order_id、shop_order_id、order_status、user_id、now_ts |
| `/api/order/query_shop_id_gray` | 1KB | is_gray、is_priority_delivery_gray、is_suggested_total_amount、is_sms_opened、is_order_list_open_ai_help_search |
| `/api/order/getNotice` | 573B | notice_list |
| `/api/order/QueryLogisticsPrintItemLatest` | 451B | address_id、company_code、template_code、address_info、printer |
| `/order/torder/front_interface_gray_shop` | 216B | gray_shop |
| `/api/order/getAftersaleAddressAndLogisticsTemplate` | 186B | has_aftersale_address、has_template、has_logistics_service、has_printer |
| `/api/order/queryCombineOrderGrayShopStatus` | 94B | status、percent |

### 营销（6 个）

| 接口路径 | 参考大小 | 顶层字段 |
|---|---:|---|
| `/marketing/promotion/v1/get_promotion_simplify_config` | 3KB | activity_count_config、discount_margin_config、gray_config、shop_statistics |
| `/marketing/promotion/v1/get_tool_offline_setting` | 804B | offline_settings |
| `/api/marketing/member/shop_info` | 162B | is_cross_border、operating_level、enter_info、user_level_config、official_account_info |
| `/marketing/promotion/v1/check_channel_product_gray` | 58B | in_gray |
| `/api/marketing/member/shop/get_pop_msg` | 48B | pop_components |
| `/api/marketing/operation_task/get_or_create_shop_operation_version` | 40B | version |

### 售后（4 个）

| 接口路径 | 参考大小 | 顶层字段 |
|---|---:|---|
| `/shopuser/aftersale/getAfterSaleListShowConfig` | 50KB | op_button_list、version、fields、order_by、batch_op_buttons |
| `/shopuser/tshopuser/getAfterSaleList` | 7KB | address_list、has_error_address、err_address_tips_msg、err_address_tips_msg_v2、err_address_tips_msg_map |
| `/shopuser/aftersale/counts` | 1KB | presale_all_audit、refund_audit、return_audit、return_receive、upload_refund |
| `/shopuser/tshopuser/listAftersaleStrategy` | 97B |  |

### 客服（2 个）

| 接口路径 | 参考大小 | 顶层字段 |
|---|---:|---|
| `/api/scale_shop/doudian_im/shop/user/unread_count` | 115B | has_doudian_im_visibility、unread_key_msg_count、unread_msg_count |
| `/api/live/content/get_peer_product_image_text_rank_list` | 110B |  |

### 用户（2 个）

| 接口路径 | 参考大小 | 顶层字段 |
|---|---:|---|
| `/api/shopbackend/btas/queryMemberAccountInfo` | 227B | Mid、MidType、UidType、Uid、ShopChargeName |
| `/api/member/dashboard/get_data_date_range` | 72B | min_date、max_date |

### 资金（2 个）

| 接口路径 | 参考大小 | 顶层字段 |
|---|---:|---|
| `/shopuser/power/eBillShopConfigs` | 158B | has_ebill_address、has_template、has_ebill_service、group |
| `/shopuser/power/getEbillShopGray` | 120B | grayEnum、grayTypes |

### 物流（1 个）

| 接口路径 | 参考大小 | 顶层字段 |
|---|---:|---|
| `/shopuser/power/logisticslist` | 58KB | abbr、logistics |

---

## 二、千川广告接口（`qianchuan.jinritemai.com`）

- 已验证去重：**155** 个接口
- 大多数接口可直接复用工作台 `.jinritemai.com` Cookie 纯 HTTP 调用（`doudian-agent qc get/post`）。
- 少数需 `msToken`/`a_bogus` 签名的页面接口，可通过 `doudian-agent qc replay` 从客户端本地 HTTP 缓存提取新鲜签名 URL 后立即重放。

| 方法 | 接口路径 | 参考大小 | 备注 |
|---|---|---:|---|
| `GET` | `/ad/api/creation/v1/audit/async-check-product` | — | 商品机审预审（不可投放判定源）：?product=<pid>&shop_id= → {status_value:pending\|passed\|rejected, dangerWords, warningWords:[{reason,reason_code,text_list,img_url_list,vid_list}]}。rejected=不可投，reason_code 1000622=价格描述违规。状态动态变化 pending→passed/rejected，需即时查 |
| `GET` | `/ad/api/creation/v1/product/check-product-delivery-type` | — | 投放类型检查：响应即 grayOutCheckResults。GET+query，参数名待精确定位 |
| `POST` | `/ad/api/creation/v1/product/get-product-detail` | — | 商品自选取数：body={productIds,scene,bizScene:"create_update",sceneSource,campaignTypeView,campaignScene,isAdlab,adlabMode,getInfoByQueryScene,needProductActivity,needProductAggActivity,needCosRatio} |
| `GET` | `/ad/api/creation/v1/product/list-products` | — | 商品自选列表（含grayOutCheckResults置灰原因）：?...&needChannelInfo=true。参数模板来自uni-creation页面JS |
| `GET` | `/ad/api/v1/account/agw/service-agent/get-need-resign-cont-customer` | 428KB |  |
| `GET` | `/ad/api/creation/v1/district/get-all-districts` | 89KB |  |
| `GET` | `/ad/api/creation/v1/district/get-all-districts-by-develop` | 77KB |  |
| `POST` | `/ad/api/data/v1/common/getUserConfAndDataSetByFrameId` | 56KB |  |
| `GET` | `/ad/api/v1/account/user/get-whitelist` | 18KB |  |
| `GET` | `/ad/api/creation/v1/ad/ad-detail-plus` | 13KB |  |
| `GET` | `/ad/api/v1/account/user/info` | 8KB |  |
| `POST` | `/ad/api/pmc/v1/config/center` | 8KB |  |
| `GET` | `/ad/api/v1/account/get-tcc-info` | 4KB |  |
| `POST` | `/ad/api/data/v1/common/getUserConfAndDataSet` | 4KB |  |
| `GET` | `/ad/api/promotion/v1/whitelisting/get_growth_libra_info_by_shopId` | 3KB |  |
| `GET` | `/ad/api/v1/account/account-info/get-customer-id` | 3KB |  |
| `GET` | `/ad/api/data/v1/diagnosis/account` | 2KB |  |
| `GET` | `/ad/api/data/v1/material/get_source_list_new` | 2KB |  |
| `GET` | `/ad/marketing/data/api/v1/diagnosis/adv_quota_data` | 2KB |  |
| `GET` | `/ad/api/creation/agw/ad/get-custom-crowd` | 1KB |  |
| `GET` | `/ad/api/tool/v1/get-copilot-entry-config` | 1KB |  |
| `GET` | `/ad/api/data/v1/common/metric/templates` | 1KB |  |
| `GET` | `/ad/api/v1/account/uni_prom/get_uniprom_auth_popupinfo` | 1KB |  |
| `GET` | `/ad/api/creation/v1/account/get-creation-data-for-awaken-customer` | 1KB |  |
| `GET` | `/ad/api/tool/v1/config/get-guide-offline-config` | 1KB |  |
| `GET` | `/ad/api/v1/account/deposit/query-goods-direct-deposit-info` | 1KB |  |
| `POST` | `/copilot/api/v1/agw/commonPush/pull/data` | 1KB |  |
| `GET` | `/ad/api/v1/account/home/tcc/waterfall` | 1014B |  |
| `GET` | `/ad/api/tool/v1/get-ai-data-briefing-upgrade-switch` | 1013B |  |
| `GET` | `/ad/api/creation/v1/uni-prom-product/default-aweme-user` | 958B |  |
| `GET` | `/ad/api/promotion/v1/redpacket/get_account_activity_info` | 839B |  |
| `GET` | `/ad/api/promotion/v1/activity/get_charge_info` | 808B |  |
| `GET` | `/ad/api/v1/account/finance/get-adv-balance` | 761B |  |
| `GET` | `/ad/api/v1/account/finance/get_adv_balance` | 761B |  |
| `GET` | `/ad/api/v1/account/shop/can-shop-use-goods-direct-deposit` | 713B |  |
| `GET` | `/ad/api/creation/get-nobid-compensate-invalid-info` | 676B |  |
| `GET` | `/ad/api/data/v1/common/getDataNotices` | 625B |  |
| `POST` | `/ad/api/pmc/v1/standard/get_summary_info` | 583B |  |
| `GET` | `/ad/api/pmc/v1/qcpx/white-list` | 547B |  |
| `GET` | `/ad/api/v1/account/agw/get-self-sign-prompt-info` | 495B |  |
| `GET` | `/ad/api/v1/account/uni_prom/get_uni_prom_config` | 468B |  |
| `GET` | `/ad/api/promotion/v1/growth/check-user` | 440B |  |
| `GET` | `/ad/api/v1/account/deposit/verify-goods-direct-deposit-entrance` | 414B |  |
| `POST` | `/ad/api/creation/v1/uni_prom/get-suggested-estimate-v2` | 381B |  |
| `GET` | `/ad/api/v1/account/home/total-balance` | 366B |  |
| `GET` | `/ad/api/creation/v1/config-manage/get-oeconfig-creation-link` | 339B |  |
| `GET` | `/ad/api/pmc/agw/uni/get-uni-prom-has-pc-delivery` | 333B |  |
| `GET` | `/ad/api/v1/account/getForbidRoi1AdInfo` | 328B |  |
| `GET` | `/ad/api/v1/account/agw/finance/verify-auto-charge-entrance` | 257B |  |
| `GET` | `/ad/api/pmc/v1/uni-promotion/get-uni-red-pocket-info` | 252B |  |
| `POST` | `/ad/api/pmc/v1/list_ads_required` | 239B |  |
| `GET` | `/ad/api/v1/account/daily-budget/get-account-budget` | 217B |  |
| `POST` | `/ad/api/pmc/v1/audit/get-repair-pack-info` | 214B |  |
| `GET` | `/ad/api/v1/account/agw/home/notices` | 207B |  |
| `GET` | `/ad/api/pmc/v1/uni-promotion/ad/get-roi2-migration-info` | 196B |  |
| `POST` | `/ad/api/data/v1/common/statQuery` | 195B |  |
| `GET` | `/ad/api/v1/account/getEcpAccountType` | 181B |  |
| `POST` | `/copilot/api/v1/agw/user/preinit` | 180B |  |
| `POST` | `/ad/api/pmc/v1/popup_frequency` | 178B |  |
| `GET` | `/ad/api/promotion/v1/activity/get_try_post_activity_config` | 173B |  |
| `GET` | `/ad/api/v1/account/get-welfare-center-info` | 171B |  |
| `GET` | `/ad/api/v1/account/agw/notice/count` | 170B |  |
| `GET` | `/ad/api/promotion/v1/activity/get_user_global_status` | 162B |  |
| `GET` | `/ad/api/data/v1/diagnosis/get-optimization-info` | 153B |  |
| `GET` | `/ad/api/tool/v1/automatic-rules/get-ecp-warning-notice` | 149B |  |
| `POST` | `/ad/api/v1/account/getRelatedShop` | 146B |  |
| `POST` | `/ad/api/data/v1/overview/getAnalysisReport` | 137B |  |
| `POST` | `/ad/api/promotion/v1/new_comers/assurance_delivery/send-self-customer-award` | 132B |  |
| `GET` | `/ad/api/v1/account/notice/qualification-change-status` | 123B |  |
| `GET` | `/nbs/api/bm/brand_matrix/list` | 120B |  |
| `GET` | `/ad/api/data/v1/home/get-recently-stat` | 116B |  |
| `GET` | `/ad/api/v1/account/finance/get-shared-budget` | 110B |  |
| `GET` | `/ad/api/v1/account/agw/get-aweme-auth-notice` | 104B |  |
| `GET` | `/ad/api/data/v1/common/getPayGmvChangeDate` | 103B |  |
| `POST` | `/ad/api/v1/account/agw/dongchedi-contract-resign/resign-validation` | 99B |  |
| `GET` | `/ad/api/v1/account/transfer/get-account-transfer-status` | 96B |  |
| `GET` | `/ad/api/pmc/v1/diagnosis/getAdvLiveAdsClean` | 94B |  |
| `POST` | `/ad/api/pmc/v1/uni-promotion/ad/list-summary` | 91B |  |
| `GET` | `/ad/api/creation/v1/ad/get-libra-min-budget-limit` | 88B |  |
| `GET` | `/ad/api/creation/v1/shop-prom/get-config-v2` | 88B |  |
| `GET` | `/ad/api/pmc/agw/ListRoi2ProductNotDeleted` | 87B |  |
| `GET` | `/ad/api/data/v1/newcomer/report/check-modal` | 86B |  |
| `GET` | `/ad/api/v1/account/agw/service-agent/need-remind` | 86B |  |
| `GET` | `/ad/api/v1/account/get-expiration-soon-redpacket-info` | 86B |  |
| `GET` | `/ad/api/tool/v1/quota/check-adv-quota-data` | 80B |  |
| `GET` | `/ad/api/tool/agw/material/check-copy-material` | 73B |  |
| `GET` | `/ad/api/pmc/v1/qcpx/video_whitelist` | 71B |  |
| `GET` | `/ad/api/creation/v1/get-overall-growth_traction` | 70B |  |
| `GET` | `/ad/api/v1/account/get-awaken-customer` | 70B |  |
| `POST` | `/copilot/api/v1/agw/whiteList` | 70B |  |
| `GET` | `/ad/ocean/api/v1/promotion/getOngoingPromotionList` | 66B |  |
| `GET` | `/ad/api/creation/v1/account/get-creation-status-for-awaken-customer` | 65B |  |
| `GET` | `/ad/api/v1/account/contract/check_adv_need_update_no_end_cont` | 65B |  |
| `GET` | `/ad/api/v1/account/contract/get-contract-notice` | 65B |  |
| `GET` | `/ad/api/v1/account/agw/get-change-subject-notice` | 63B |  |
| `POST` | `/copilot/api/v1/agw/commonPush/unread/query` | 63B |  |
| `GET` | `/ad/api/pmc/agw/QueryCommissionKeyProducts` | 62B |  |
| `GET` | `/ad/api/pmc/v1/uni-promotion/ad/check-grab-first-screen-limit` | 61B |  |
| `GET` | `/ad/api/v1/account/get_adv_deposit_notify` | 61B |  |
| `GET` | `/ad/api/pmc/v1/ad/get_coll_ad_ids` | 59B |  |
| `GET` | `/ad/api/pmc/v1/mallProduct/getActivityCenterInfo` | 59B |  |
| `GET` | `/ad/api/v1/account/agw/daily-budget/get-remain-update-times` | 58B |  |
| `GET` | `/copilot/api/v1/agw/session/human/latest` | 56B |  |
| `GET` | `/ad/api/creation/v1/redpacket/getBrandPromotionTaskStatus` | 47B |  |
| `GET` | `/ad/api/pmc/v1/get_out_budget_campaign_info` | 47B |  |
| `GET` | `/ad/api/pmc/v1/get_out_budget_plan_info` | 47B |  |
| `GET` | `/ad/api/promotion/v1/activity/getSummaryForTrialDelivery` | 47B |  |
| `GET` | `/ad/api/promotion/v1/get_auto_auth_guide` | 47B |  |
| `GET` | `/ad/api/v1/account/newcomer-roi2/get-adv-label` | 46B |  |
| `POST` | `/ad/api/v1/account/agw/copilot/check-doudian-hit-libra` | 42B |  |
| `POST` | `/ad/api/v1/account/agw/dongchedi-contract-resign/is-contract-resign-needed` | 42B |  |
| `GET` | `/ad/api/creation/agw/aweme/getAutoAwemeMutualExclusion` | — |  |
| `GET` | `/ad/api/creation/agw/creative/get-dynamic-pack` | — |  |
| `GET` | `/ad/api/creation/agw/creative/get-or-search-title-library` | — |  |
| `GET` | `/ad/api/creation/agw/creative/get-suggested-creative-title` | — |  |
| `GET` | `/ad/api/creation/material/auth-key` | — |  |
| `GET` | `/ad/api/creation/material/batch-get-video-analysis-type` | — |  |
| `GET` | `/ad/api/creation/material/get-items-by-product` | — |  |
| `GET` | `/ad/api/creation/material/get-scene-key-map` | — |  |
| `GET` | `/ad/api/creation/material/image-list` | — |  |
| `GET` | `/ad/api/creation/material/video-list` | — |  |
| `GET` | `/ad/api/creation/v1/activity/get-roi2-product-redpacket-info-in-tab` | — |  |
| `GET` | `/ad/api/creation/v1/ad/ad-detail-basic` | — |  |
| `GET` | `/ad/api/creation/v1/ad/adDetail` | — |  |
| `GET` | `/ad/api/creation/v1/ad/blockVideoMaterial` | — |  |
| `GET` | `/ad/api/creation/v1/aweme/get-account-risk-defense` | — |  |
| `GET` | `/ad/api/creation/v1/aweme/get-aweme-list-v2` | — |  |
| `GET` | `/ad/api/creation/v1/get-qcpx-open-rate` | — |  |
| `GET` | `/ad/api/creation/v1/material/check-text` | — |  |
| `GET` | `/ad/api/creation/v1/material/get-ebp-group-video-list` | — |  |
| `GET` | `/ad/api/creation/v1/material/get-high-quality-video-materials` | — |  |
| `GET` | `/ad/api/creation/v1/material/get-recommend-product-material` | — |  |
| `GET` | `/ad/api/creation/v1/material/get-source-list` | — |  |
| `GET` | `/ad/api/creation/v1/material/get-video-play-info` | — |  |
| `GET` | `/ad/api/creation/v1/one-click-creation/getAggregationInfo` | — |  |
| `GET` | `/ad/api/creation/v1/product/product-detail-info` | — |  |
| `GET` | `/ad/api/creation/v1/shop-prom/get-ad-info` | — |  |
| `GET` | `/ad/api/creation/v1/shop-prom/get-option` | — |  |
| `GET` | `/ad/api/data/v1/promotion/uniPromHasPcDelivery` | — |  |
| `GET` | `/ad/api/pmc/v1/audit/get_scene_key_map` | — |  |
| `POST` | `/ad/api/pmc/v1/product/list` | — |  |
| `GET` | `/ad/api/pmc/v1/uni-promotion/material/check-ad-material-usage` | — |  |
| `GET` | `/ad/api/pmc/v1/uni-promotion/material/get-ad-material-counts` | — |  |
| `GET` | `/ad/api/promotion/agw/IsAdvHitGrandPromotion` | — |  |
| `GET` | `/ad/api/promotion/v1/material/get-video-resource` | — |  |
| `GET` | `/ad/api/promotion/v1/whitelisting/award_send_ab_info` | — |  |
| `GET` | `/ad/api/promotion/v1/whitelisting/promotion_money_abtest` | — |  |
| `GET` | `/ad/api/tool/v1/creative/get-material-source-list` | — |  |
| `GET` | `/ad/api/tool/v1/tag-library/get-material-tags` | — |  |
| `GET` | `/ad/api/v1/account/ebp/get-ebp-group-infos` | — |  |
| `GET` | `/ad/api/v1/account/get-customer-info` | — |  |
| `GET` | `/ad/api/v1/account/get-uni-login` | — |  |
| `GET` | `/ad/api/v1/account/shop/get-shop-limit-status` | — |  |
| `GET` | `/ad/api/v1/account/uni_prom/allow_product_mall_uni_prom` | — |  |
| `GET` | `/ad/api/v1/account/user-list` | — |  |

---

## 三、暂不可用 / 需补充参数的抖店接口（26 个）

- `/api/commop/business_chance_center/shop_full_category/list` — HTTP Error 400: Bad Request
- `/api/marketing/audience/get_operation_strategy_audience` — 返回非 0 状态码（code=628002001）
- `/api/marketing/member/shop/get_config_process_for_bar` — 返回非 0 状态码（code=628002001）
- `/api/marketing/member/shop/status` — 返回非 0 状态码（code=628002001）
- `/api/only_server/config/get` — 返回非 0 状态码（code=-1）
- `/api/order/getPackageConfig` — 返回非 0 状态码（code=10003）
- `/byteshop/broadcast/getFrontierAccessInfo` — 返回非 0 状态码（code=4000）
- `/compass_api/config_center/data_range_v2` — 返回非 0 状态码（code=621000601）
- `/compass_api/fe_dynamic/page/schema/v2` — 返回非 0 状态码（code=10002）
- `/compass_api/shop/mall/dd_search/after_watch/author_video_list` — 返回非 0 状态码（code=621100601）
- `/compass_api/shop/mall/dd_search/search_analysis/core_data` — 返回非 0 状态码（code=621100702）
- `/compass_api/shop/mall/dd_search/search_analysis/core_data_trend_v2` — 返回非 0 状态码（code=621100702）
- `/compass_api/shop/mall/search_diagnosis/batch_tool_card_v2` — 返回非 0 状态码（code=100008）
- `/compass_api/shop/mall/search_diagnosis/tab_num_v2` — 返回非 0 状态码（code=621100702）
- `/compass_api/shop/video/account_analysis/core_index` — 返回非 0 状态码（code=100003）
- `/doudian/ai/get_ai_page_config` — HTTP Error 400: Bad Request
- `/ecomauth/loginv1/get_login_user_detail_info` — 返回非 0 状态码（code=4000）
- `/ecomauth/loginv1/sso_mode` — 返回非 0 状态码（code=4000）
- `/governance/shop/appeal/ab_config` — HTTP Error 404: Not Found
- `/governance/shop/penalty/get_high_frequency_penalty` — HTTP Error 404: Not Found
- `/governance/shop/penalty/v3/ab_config` — HTTP Error 404: Not Found
- `/governance/shop/penalty/v3/get_ticket_list` — HTTP Error 404: Not Found
- `/marketing/activity/v1/get_activity_gray?activity_id=0` — 返回非 0 状态码（code=520300005）
- `/marketing/pc/v1/common/check_new_merchant` — HTTP Error 400: Bad Request
- `/product_diagnose/tproduct/get_diagnose_product_list` — 返回非 0 状态码（code=10001）
- `/shopuser/power/getPackageFastTagInfo` — 返回非 0 状态码（code=602712501）
