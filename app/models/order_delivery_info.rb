class OrderDeliveryInfo < ApplicationRecord
  belongs_to :order
  before_save :set_status
  PENDING = 'pending'
  DELIVERED = 'delivered'
  FAILED = 'delivery_failed'

  STATUSES = [PENDING, DELIVERED, FAILED].freeze

  validates :status, inclusion: { in: STATUSES }, allow_blank: true, if: :status_changed?
  validates :order_id, uniqueness: true, on: :create

  def set_status
    self.status = PENDING if self.status.blank?
  end
end
