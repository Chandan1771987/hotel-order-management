class Order < ApplicationRecord
  belongs_to :menu_item
  belongs_to :customer_info, foreign_key: :customer_id
  has_one :order_payment_info, dependent: :destroy
  has_one :order_delivery_info, dependent: :destroy

  after_create :create_order_payment_info
  after_create :create_order_delivery_info

  KEYS = [:quantity, :order_placed_type]

  IN_PERSON = 'in_person'
  ONLINE = 'online'
  PLACED_TYPES = [IN_PERSON, ONLINE].freeze

  RECEIVED = 'received'
  PREPARING = 'preparing'
  READY = 'ready'
  COMPLETED = 'completed'
  CANCELLED = 'cancelled'
  NEXT_STATUS = { RECEIVED => PREPARING, PREPARING => READY, READY => COMPLETED }.freeze
  OPEN_STATUSES = NEXT_STATUS.keys.freeze
  STATUSES = [*OPEN_STATUSES, COMPLETED, CANCELLED].freeze

  scope :open, -> { where(status: OPEN_STATUSES) }
  scope :not_cancelled, -> { where.not(status: CANCELLED) }

  validates :status, inclusion: { in: STATUSES }
  validates :quantity, numericality: { only_integer: true, greater_than: 0 }
  validates :order_placed_type, inclusion: { in: PLACED_TYPES }, if: :order_placed_type_changed?

  validate :menu_item_is_available, if: :menu_item_id_changed?

  before_validation :set_unit_price, if: :menu_item_id_changed?

  def price
    unit_price * quantity.to_i
  end

  def open?
    OPEN_STATUSES.include?(status)
  end

  def available_statuses
    open? ? [NEXT_STATUS[status], CANCELLED] : []
  end

  def move_to(new_status)
    with_lock do
      available_statuses.include?(new_status) && update_columns(status: new_status, updated_at: Time.current)
    end
  end

  def self.create_order(params: )
    order = new(params.slice(:menu_item_id, *KEYS))
    order.customer_info = CustomerInfo.new(params.slice(*CustomerInfo::KEYS))
    order.save
    order
  end

  def create_order_payment_info
    OrderPaymentInfo.create!(order_id: self.id, payment_type: self.order_placed_type.presence || ONLINE)
  end

  def create_order_delivery_info
    OrderDeliveryInfo.create!(order_id: self.id)
  end

  def payment_info
    order_payment_info
  end

  def delivery_info
    order_delivery_info
  end

  private

  def menu_item_is_available
    errors.add(:menu_item, 'is not available') if menu_item && !menu_item.available?
  end

  def set_unit_price
    self.unit_price = menu_item.price if menu_item
  end
end
