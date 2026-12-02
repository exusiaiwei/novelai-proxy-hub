<script setup lang="ts">
import { NCard } from 'naive-ui'
</script>

<template>
  <div class="legal-page">
    <NCard :bordered="false">
      <div class="legal-content">
        <h1>隐私政策</h1>
        <p class="update-date">最后更新：2026年6月1日</p>

        <p>本平台重视您的隐私。本隐私政策说明当您使用我们的网站、管理后台、API 网关和相关服务时，我们如何收集、使用、存储、共享和保护个人信息。</p>
        <p>本服务为小群体公益性质，不涉及任何费用，亦不涉及支付、订阅、开票等商业行为。</p>

        <h2>1. 我们收集的信息</h2>
        <p><strong>账户信息：</strong> 用户名、登录方式、邀请关系以及您接受本条款的时间。</p>
        <p><strong>认证与安全信息：</strong> 登录记录、IP 地址、设备信息、验证码状态、风控数据和安全日志。</p>
        <p><strong>服务使用信息：</strong> API 密钥元数据、请求时间、模型类型、生成参数（仅用于计算消耗积分的额度，不作他用）、额度消耗、用量统计、错误日志。</p>
        <p><strong>用户输入与输出：</strong> 您通过网站或 API 提交的提示词（Prompt）、参考图、模型选择和其他生成参数，以及上游 NovelAI 服务返回的生成图像与元数据。除审核、安全或法律要求外，我们不存储核心业务内容。</p>

        <h2>2. 我们如何使用信息</h2>
        <ul>
          <li>创建账户、验证身份、保持用户登录状态以及保护账户安全。</li>
          <li>提供 API 网关、图像生成服务、额度管理和支持服务。</li>
          <li>监控服务质量、排查问题、衡量用量、改进产品体验以及维护系统安全。</li>
          <li>对生成的图像进行合规审核、内容安全过滤和滥用检测。</li>
          <li>遵守法律、监管要求、争议解决以及上游服务提供商（NovelAI）的政策。</li>
        </ul>

        <h2>3. 数据存储与保护</h2>
        <p>我们依据适用法律采取合理的技术与组织措施，保护您的个人信息安全，并仅在为实现本政策所述目的所必需的范围内处理和存储您的信息。</p>

        <h2>4. 数据留存</h2>
        <ul>
          <li><strong>基本账户信息：</strong> 在账户处于有效状态期间保留，通常在账户关闭后 30 天内匿名化或删除。</li>
          <li><strong>认证、登录和安全日志：</strong> 通常保留 12 个月。</li>
          <li><strong>API 请求与用量记录：</strong> 通常保留 24 个月，以支持争议解决和安全审计。</li>
          <li><strong>用户输入与输出：</strong> 除审核、安全或法律要求外，不留存任何提示词、参考图或生成图像。</li>
        </ul>

        <h2>5. 您的权利</h2>
        <p>在适用法律允许的范围内，您可请求访问、更正、删除、导出您的个人信息或限制对其的处理，并可撤回同意或关闭账户。</p>

        <h2>6. 儿童与未成年人</h2>
        <p>本服务主要面向成年人和具有完全行为能力的用户。鉴于图像生成服务的性质，我们要求用户须年满 18 岁或您所在司法管辖区法律所定义的成年年龄。</p>

        <h2>7. 安全措施</h2>
        <p>我们采用合理的技术与组织措施保护个人信息，包括访问控制、加密传输（TLS/HTTPS）、日志审计、风控分析和最小权限访问。任何互联网服务都无法保证绝对安全。</p>

        <h2>8. 政策更新</h2>
        <p>我们可不时更新本政策。更新后的版本将发布于本页面，并自发布之时或指定日期起生效。重大变更我们将通过网站公告或电子邮件等方式提前通知。</p>

        <h2>9. 联系我们</h2>
        <p>如您对本隐私政策或我们的个人信息处理方式有任何疑问，请通过产品界面的"联系我们"入口与我们联系。</p>
      </div>
    </NCard>
  </div>
</template>

<style scoped>
.legal-page {
  max-width: 800px;
  margin: 0 auto;
}

.legal-content {
  line-height: 1.8;
  font-size: 14px;
}

.legal-content h1 {
  font-size: 22px;
  margin-bottom: 4px;
}

.legal-content h2 {
  font-size: 16px;
  margin-top: 24px;
  margin-bottom: 8px;
  color: #b89838;
}

.update-date {
  font-size: 12px;
  opacity: 0.6;
  margin-bottom: 16px;
}

.legal-content ul {
  padding-left: 20px;
}

.legal-content li {
  margin-bottom: 4px;
}
</style>
